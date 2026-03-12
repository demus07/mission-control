"""
Entry point for the agent worker service.
Usage:
  python -m workers.run
  python -m workers.run --agent content-creator
  python -m workers.run --validate
"""
import argparse
import asyncio
import logging
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "backend"))
sys.path.insert(0, PROJECT_ROOT)

from app.workers.agent_config import AGENTS_BY_ID
from app.workers.orchestrator import AgentWorker, run_all
from app.workers.persona_loader import validate_all

logging.basicConfig(level=os.getenv("WORKER_LOG_LEVEL", "INFO"), format="%(asctime)s [%(name)s] %(message)s")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", default=None)
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()

    validate_all()
    if args.validate:
        print("✓ Validation passed. Exiting.")
        return
    if args.agent:
        if args.agent not in AGENTS_BY_ID:
            print(f"Unknown agent: {args.agent}. Valid: {list(AGENTS_BY_ID.keys())}")
            raise SystemExit(1)
        worker = AgentWorker(args.agent, os.getenv("INTERNAL_API_URL", "http://localhost:8000"))
        await worker.run_forever()
        return
    await run_all()


if __name__ == "__main__":
    asyncio.run(main())
