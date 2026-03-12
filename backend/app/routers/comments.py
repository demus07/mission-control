from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database import get_session
from app.models.comment import Comment, CommentCreate
from app.models.feed_event import FeedEvent
from app.models.task import Task
from app.realtime import broadcaster

router = APIRouter(prefix="/api/tasks", tags=["comments"])


def serialize_comment(comment: Comment) -> dict:
    return {
        "id": comment.id,
        "task_id": comment.task_id,
        "agent_id": comment.agent_id,
        "content": comment.content,
        "created_at": comment.created_at.isoformat(),
    }


@router.get("/{task_id}/comments")
def list_comments(task_id: str, session: Session = Depends(get_session)) -> list[Comment]:
    if not session.get(Task, task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return session.exec(select(Comment).where(Comment.task_id == task_id).order_by(Comment.created_at)).all()


@router.post("/{task_id}/comments", status_code=201)
async def add_comment(task_id: str, payload: CommentCreate, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    comment = Comment(task_id=task_id, **payload.model_dump())
    session.add(comment)
    session.commit()
    session.refresh(comment)

    feed = FeedEvent(
        event_type="comment",
        agent_id=payload.agent_id,
        task_id=task_id,
        message=f"{payload.agent_id} commented on \"{task.title}\"",
        details={"task_title": task.title, "content": payload.content},
    )
    session.add(feed)
    session.commit()
    session.refresh(feed)

    await broadcaster.broadcast(
        {
            "type": "comment_added",
            "comment": serialize_comment(comment),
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
    return serialize_comment(comment)
