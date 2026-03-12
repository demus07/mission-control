import os
import shutil
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "backend"))
sys.path.insert(0, PROJECT_ROOT)

from app.workers.persona_loader import validate_all
from app.workers.runtime import RUNTIME


def main():
    validate_all()
    if RUNTIME == "codex" and shutil.which("codex") is None:
        raise SystemExit("codex CLI not found")
    if RUNTIME == "openclaw" and not os.getenv("OPENCLAW_GATEWAY_URL"):
        raise SystemExit("OPENCLAW_GATEWAY_URL is required for openclaw runtime")
    if RUNTIME == "anthropic" and not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is required for anthropic runtime")
    print(f"✓ Worker runtime healthy: {RUNTIME}")


if __name__ == "__main__":
    main()
