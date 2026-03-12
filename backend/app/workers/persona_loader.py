import os
from functools import lru_cache
from pathlib import Path

from app.workers.agent_config import AGENTS_BY_ID

AGENCY_AGENTS_PATH = Path(os.getenv("AGENCY_AGENTS_PATH", "./agency-agents-lib"))


@lru_cache(maxsize=None)
def load_persona(agent_id: str) -> str:
    agent = AGENTS_BY_ID.get(agent_id)
    if not agent:
        raise ValueError(f"Unknown agent_id: {agent_id}")
    path = AGENCY_AGENTS_PATH / agent["persona_file"]
    if not path.exists():
        raise FileNotFoundError(
            f"Persona file missing: {path}\n"
            "Fix: git clone https://github.com/msitarzewski/agency-agents.git agency-agents-lib"
        )
    return path.read_text(encoding="utf-8")


def validate_all() -> None:
    missing: list[str] = []
    for agent in AGENTS_BY_ID.values():
        path = AGENCY_AGENTS_PATH / agent["persona_file"]
        if not path.exists():
            missing.append(f"{agent['id']} -> {path}")
    if missing:
        raise RuntimeError("Missing persona files:\n" + "\n".join(missing))
    print(f"✓ All {len(AGENTS_BY_ID)} agent personas loaded from {AGENCY_AGENTS_PATH}")
