from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database import get_session
from app.models.agent import Agent, AgentCreate, AgentUpdate, HeartbeatPayload
from app.models.notification import Notification
from app.models.task import Task
from app.realtime import broadcaster
from app.routers.tasks import serialize_task

router = APIRouter(prefix="/api/agents", tags=["agents"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def serialize_agent(agent: Agent) -> dict:
    return {
        "id": agent.id,
        "name": agent.name,
        "role": agent.role,
        "badge_type": agent.badge_type,
        "avatar_color": agent.avatar_color,
        "avatar_emoji": agent.avatar_emoji,
        "status": agent.status,
        "last_heartbeat": agent.last_heartbeat.isoformat() if agent.last_heartbeat else None,
        "current_task_id": agent.current_task_id,
        "created_at": agent.created_at.isoformat(),
    }


@router.get("")
def list_agents(session: Session = Depends(get_session)) -> list[Agent]:
    return session.exec(select(Agent).order_by(Agent.name)).all()


@router.get("/{agent_id}")
def get_agent(agent_id: str, session: Session = Depends(get_session)) -> Agent:
    agent = session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.post("", status_code=201)
async def create_agent(payload: AgentCreate, session: Session = Depends(get_session)) -> dict:
    agent = Agent.model_validate(payload)
    session.add(agent)
    session.commit()
    session.refresh(agent)
    serialized = serialize_agent(agent)
    await broadcaster.broadcast({"type": "agent_created", "agent": serialized})
    return serialized


@router.patch("/{agent_id}")
async def update_agent(agent_id: str, payload: AgentUpdate, session: Session = Depends(get_session)) -> dict:
    agent = session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(agent, field, value)
    session.add(agent)
    session.commit()
    session.refresh(agent)
    serialized = serialize_agent(agent)
    await broadcaster.broadcast({"type": "agent_status", "agent": serialized})
    return serialized


@router.post("/{agent_id}/heartbeat")
async def heartbeat(agent_id: str, payload: HeartbeatPayload, session: Session = Depends(get_session)) -> dict:
    agent = session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    agent.status = payload.status
    agent.current_task_id = payload.current_task_id
    agent.last_heartbeat = utcnow()
    session.add(agent)
    session.commit()
    assigned_tasks = session.exec(select(Task).where(Task.assigned_to == agent_id).order_by(Task.updated_at.desc())).all()
    notifications = session.exec(
        select(Notification).where(Notification.to_agent_id == agent_id, Notification.read.is_(False)).order_by(Notification.created_at.desc())
    ).all()
    await broadcaster.broadcast(
        {
            "type": "agent_status",
            "agent": serialize_agent(agent),
            "heartbeat": {"soul_hash": payload.soul_hash, "current_task_id": payload.current_task_id},
        }
    )
    return {
        "agent_id": agent_id,
        "status": agent.status,
        "pending_notifications": [
            {
                "id": notification.id,
                "from_agent_id": notification.from_agent_id,
                "task_id": notification.task_id,
                "message": notification.message,
            }
            for notification in notifications
        ],
        "assigned_tasks": [serialize_task(task) for task in assigned_tasks[:5]],
        "soul_sync": {"soul_hash": payload.soul_hash, "last_heartbeat": agent.last_heartbeat.isoformat()},
    }
