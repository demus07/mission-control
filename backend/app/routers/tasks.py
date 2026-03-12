from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlmodel import Session, select

from app.models.agent import Agent
from app.models.artifact import Artifact
from app.database import get_session
from app.models.comment import Comment
from app.models.feed_event import FeedEvent
from app.models.notification import Notification
from app.models.task import Task, TaskClaim, TaskCreate, TaskDetail, TaskMove, TaskUpdate
from app.realtime import broadcaster

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

STATUSES = ["inbox", "assigned", "in_progress", "review", "done"]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def serialize_task_with_comments(task: Task, session: Session) -> TaskDetail:
    comments = session.exec(select(Comment).where(Comment.task_id == task.id).order_by(Comment.created_at)).all()
    return TaskDetail(**serialize_task(task), comments=comments)


def serialize_task(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "assigned_to": task.assigned_to,
        "tags": task.tags,
        "position": task.position,
        "claimed_by": task.claimed_by,
        "claimed_at": task.claimed_at.isoformat() if task.claimed_at else None,
        "locked_until": task.locked_until.isoformat() if task.locked_until else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


@router.get("")
def list_tasks(
    status: str | None = Query(default=None),
    assigned_to: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    session: Session = Depends(get_session),
):
    query = select(Task)
    if status:
        query = query.where(Task.status == status)
    if assigned_to:
        query = query.where(Task.assigned_to == assigned_to)
    query = query.order_by(Task.status, Task.position, Task.updated_at.desc())
    if limit:
        query = query.limit(limit)
    tasks = session.exec(query).all()
    if status or assigned_to:
        return [serialize_task(task) for task in tasks]
    grouped = {status: [] for status in STATUSES}
    for task in tasks:
        grouped.setdefault(task.status, []).append(task)
    return {status_key: [serialize_task(task) for task in grouped[status_key]] for status_key in grouped}


@router.get("/{task_id}")
def get_task(task_id: str, session: Session = Depends(get_session)) -> TaskDetail:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return serialize_task_with_comments(task, session)


@router.post("", status_code=201)
async def create_task(payload: TaskCreate, session: Session = Depends(get_session)) -> dict:
    task = Task.model_validate(payload)
    siblings = session.exec(select(Task).where(Task.status == task.status).order_by(Task.position)).all()
    task.position = len(siblings) if payload.position == 0 else payload.position
    task.updated_at = utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)

    if task.assigned_to:
        feed = FeedEvent(
            event_type="task_created",
            agent_id=task.assigned_to,
            task_id=task.id,
            message=f"{task.assigned_to} created \"{task.title}\"",
            details={"task_title": task.title, "status": task.status},
        )
        session.add(feed)
        session.commit()
        session.refresh(feed)
    serialized = serialize_task(task)
    await broadcaster.broadcast({"type": "task_created", "task": serialized})
    return serialized


@router.patch("/{task_id}")
async def update_task(task_id: str, payload: TaskUpdate, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    task.updated_at = utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)

    actor = task.assigned_to or "jarvis"
    feed = FeedEvent(
        event_type="task_updated",
        agent_id=actor,
        task_id=task.id,
        message=f"{actor} updated \"{task.title}\"",
        details={"task_title": task.title, "status": task.status},
    )
    session.add(feed)
    session.commit()
    serialized = serialize_task(task)
    await broadcaster.broadcast({"type": "task_updated", "task": serialized})
    return serialized


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str, session: Session = Depends(get_session)) -> None:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    agents = session.exec(select(Agent).where(Agent.current_task_id == task_id)).all()
    comments = session.exec(select(Comment).where(Comment.task_id == task_id)).all()
    artifacts = session.exec(select(Artifact).where(Artifact.task_id == task_id)).all()
    notifications = session.exec(select(Notification).where(Notification.task_id == task_id)).all()
    feed_events = session.exec(select(FeedEvent).where(FeedEvent.task_id == task_id)).all()
    for agent in agents:
        agent.current_task_id = None
        session.add(agent)
    for comment in comments:
        session.delete(comment)
    for artifact in artifacts:
        session.delete(artifact)
    for notification in notifications:
        session.delete(notification)
    for feed_event in feed_events:
        session.delete(feed_event)
    session.delete(task)
    session.commit()
    await broadcaster.broadcast({"type": "task_deleted", "task_id": task_id})


@router.post("/{task_id}/move")
async def move_task(task_id: str, payload: TaskMove, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if payload.status not in STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")

    source_status = task.status
    source_tasks = session.exec(select(Task).where(Task.status == source_status, Task.id != task_id).order_by(Task.position)).all()
    for index, item in enumerate(source_tasks):
        item.position = index
        item.updated_at = utcnow()
        session.add(item)

    destination = session.exec(select(Task).where(Task.status == payload.status, Task.id != task_id).order_by(Task.position)).all()
    destination.insert(min(payload.position, len(destination)), task)
    for index, item in enumerate(destination):
        item.status = payload.status
        item.position = index
        item.updated_at = utcnow()
        session.add(item)
    session.commit()
    session.refresh(task)

    actor = task.assigned_to or "jarvis"
    feed = FeedEvent(
        event_type="task_moved",
        agent_id=actor,
        task_id=task.id,
        message=f"{actor} moved \"{task.title}\" to {payload.status.replace('_', ' ')}",
        details={"task_title": task.title, "status": task.status, "position": task.position},
    )
    session.add(feed)
    session.commit()
    session.refresh(feed)

    await broadcaster.broadcast(
        {
            "type": "task_moved",
            "task": serialize_task(task),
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
    )
    return serialize_task(task)


@router.post("/{task_id}/claim")
async def claim_task(task_id: str, payload: TaskClaim, session: Session = Depends(get_session)) -> dict:
    result = session.execute(
        text(
            """
            UPDATE task
            SET claimed_by = :agent_id,
                claimed_at = NOW(),
                locked_until = NOW() + INTERVAL '10 minutes',
                assigned_to = :agent_id,
                status = 'assigned',
                updated_at = NOW()
            WHERE id = :task_id
              AND (claimed_by IS NULL OR locked_until < NOW())
              AND status IN ('inbox', 'review', 'assigned')
            RETURNING id
            """
        ),
        {"agent_id": payload.agent_id, "task_id": task_id},
    ).fetchone()
    if not result:
        raise HTTPException(status_code=409, detail="Task already claimed")
    session.commit()
    task = session.get(Task, task_id)
    feed = FeedEvent(
        event_type="task_claimed",
        agent_id=payload.agent_id,
        task_id=task_id,
        message=f"{payload.agent_id} claimed \"{task.title if task else task_id}\"",
        details={"task_id": task_id},
    )
    session.add(feed)
    session.commit()
    session.refresh(feed)
    await broadcaster.broadcast(
        {
            "type": "task_claimed",
            "task_id": task_id,
            "agent_id": payload.agent_id,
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
    )
    return {"claimed": True}


@router.post("/{task_id}/release")
async def release_task(task_id: str, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.claimed_by = None
    task.claimed_at = None
    task.locked_until = None
    if task.status == "assigned":
        task.status = "inbox"
        task.assigned_to = None
    task.updated_at = utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)
    await broadcaster.broadcast({"type": "task_released", "task": serialize_task(task)})
    return {"released": True}
