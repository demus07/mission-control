from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.database import get_session
from app.models.feed_event import FeedEvent
from app.realtime import broadcaster

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/openclaw")
async def receive_openclaw_event(payload: dict, session: Session = Depends(get_session)) -> dict:
    agent_id = payload.get("agent_id", "jarvis")
    task_id = payload.get("task_id")
    event_type = payload.get("event_type", "agent_status")
    message = payload.get("message", "OpenClaw lifecycle event received")
    feed = FeedEvent(
        event_type=event_type,
        agent_id=agent_id,
        task_id=task_id,
        message=message,
        details=payload,
    )
    session.add(feed)
    session.commit()
    session.refresh(feed)
    event = {
        "type": "feed_event",
        "feed_event": {
            "id": feed.id,
            "event_type": feed.event_type,
            "agent_id": feed.agent_id,
            "task_id": feed.task_id,
            "message": feed.message,
            "metadata": feed.details,
            "created_at": feed.created_at.isoformat(),
        },
    }
    await broadcaster.broadcast(event)
    return {"received": True, "event_id": feed.id}
