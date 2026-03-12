from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.database import get_session
from app.models.feed_event import FeedEvent
from app.models.notification import Notification, NotificationCreate
from app.realtime import broadcaster

router = APIRouter(tags=["notifications"])


def serialize_notification(notification: Notification) -> dict:
    return {
        "id": notification.id,
        "to_agent_id": notification.to_agent_id,
        "from_agent_id": notification.from_agent_id,
        "task_id": notification.task_id,
        "message": notification.message,
        "read": notification.read,
        "created_at": notification.created_at.isoformat(),
    }


@router.get("/api/agents/{agent_id}/notifications")
def list_agent_notifications(
    agent_id: str,
    read: bool | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[dict]:
    query = select(Notification).where(Notification.to_agent_id == agent_id)
    if read is not None:
        query = query.where(Notification.read == read)
    notifications = session.exec(query.order_by(Notification.created_at.desc())).all()
    return [serialize_notification(notification) for notification in notifications]


@router.post("/api/notifications", status_code=201)
async def create_notification(payload: NotificationCreate, session: Session = Depends(get_session)) -> dict:
    notification = Notification(**payload.model_dump())
    session.add(notification)
    feed_event = FeedEvent(
        event_type="agent_status",
        agent_id=payload.from_agent_id,
        task_id=payload.task_id,
        message=f"{payload.from_agent_id} mentioned @{payload.to_agent_id}",
        details={"message": payload.message, "to_agent_id": payload.to_agent_id},
    )
    session.add(feed_event)
    session.commit()
    session.refresh(notification)
    session.refresh(feed_event)
    await broadcaster.broadcast(
        {
            "type": "notification_created",
            "notification": serialize_notification(notification),
            "feed_event": {
                "id": feed_event.id,
                "event_type": feed_event.event_type,
                "agent_id": feed_event.agent_id,
                "task_id": feed_event.task_id,
                "message": feed_event.message,
                "metadata": feed_event.details,
                "created_at": feed_event.created_at.isoformat(),
            },
        }
    )
    return serialize_notification(notification)


@router.patch("/api/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, session: Session = Depends(get_session)) -> dict:
    notification = session.get(Notification, notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.read = True
    session.add(notification)
    session.commit()
    session.refresh(notification)
    return serialize_notification(notification)
