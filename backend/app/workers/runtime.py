import asyncio
import os
import shutil
import tempfile
from pathlib import Path

RUNTIME = os.getenv("AGENT_RUNTIME", "codex").lower()


async def execute(prompt: str, agent_id: str, working_dir: str = ".") -> str:
    if RUNTIME == "codex":
        return await _run_codex(prompt, working_dir)
    if RUNTIME == "openclaw":
        return await _run_openclaw(prompt, agent_id)
    if RUNTIME == "anthropic":
        return await _run_anthropic_direct(prompt, agent_id)
    raise ValueError(f"Unknown AGENT_RUNTIME: {RUNTIME}")


async def _run_codex(prompt: str, working_dir: str) -> str:
    if shutil.which("codex") is None:
        raise RuntimeError("codex CLI not found in PATH")
    configured_model = os.getenv("CODEX_MODEL", "").strip()
    timeout_sec = int(os.getenv("CODEX_TIMEOUT_SEC", "300"))
    retries = max(1, int(os.getenv("CODEX_RETRIES", "2")))
    attempts = [configured_model] if configured_model else [None]
    if configured_model:
        attempts.append(None)

    last_error = ""
    for model in attempts:
        for attempt in range(retries):
            output_file = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
            output_file.close()
            args = [
                "codex",
                "exec",
                "--dangerously-bypass-approvals-and-sandbox",
                "--skip-git-repo-check",
                "--output-last-message",
                output_file.name,
                "-",
            ]
            if model:
                args[3:3] = ["--model", model]
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=working_dir,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", "")},
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(prompt.encode()), timeout=timeout_sec)
                if proc.returncode == 0:
                    text = Path(output_file.name).read_text(encoding="utf-8").strip()
                    return text or stdout.decode()
                combined = stderr.decode() or stdout.decode()
                last_error = combined
                if model and "not supported when using Codex with a ChatGPT account" in combined:
                    break
            except asyncio.TimeoutError:
                proc.kill()
                await proc.communicate()
                partial = Path(output_file.name).read_text(encoding="utf-8").strip()
                if partial:
                    return partial
                last_error = f"codex exec timed out after {timeout_sec}s"
                if attempt < retries - 1:
                    continue
            finally:
                Path(output_file.name).unlink(missing_ok=True)
            if "not supported when using Codex with a ChatGPT account" in last_error:
                break
            if attempt < retries - 1:
                await asyncio.sleep(2)
                continue
            break
    raise RuntimeError(f"codex exec failed: {last_error}")


async def _run_openclaw(prompt: str, agent_id: str) -> str:
    import aiohttp

    gateway_url = os.getenv("OPENCLAW_GATEWAY_URL")
    token = os.getenv("OPENCLAW_GATEWAY_TOKEN", "")
    if not gateway_url:
        raise RuntimeError("OPENCLAW_GATEWAY_URL is required for AGENT_RUNTIME=openclaw")
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{gateway_url}/api/run",
            json={"agent_id": agent_id, "prompt": prompt},
            headers={"Authorization": f"Bearer {token}"},
            timeout=aiohttp.ClientTimeout(total=120),
        ) as response:
            result = await response.json()
            return result.get("output", "")


async def _run_anthropic_direct(prompt: str, agent_id: str) -> str:
    import anthropic

    client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
    if agent_id == "studio-producer":
        model = os.getenv("ANTHROPIC_LEAD_MODEL", "claude-opus-4-5")
    message = await client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
