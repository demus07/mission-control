from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.models.agent import Agent
from app.models.task import Task

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
def get_stats(session: Session = Depends(get_session)) -> dict[str, int]:
    agents = session.exec(select(Agent)).all()
    tasks = session.exec(select(Task)).all()
    return {
        "agents_active": sum(1 for agent in agents if agent.status != "offline"),
        "tasks_in_queue": len(tasks),
    }
