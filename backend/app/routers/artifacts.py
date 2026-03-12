from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database import get_session
from app.models.artifact import Artifact, ArtifactCreate
from app.models.feed_event import FeedEvent
from app.models.task import Task
from app.realtime import broadcaster

router = APIRouter(prefix="/api/tasks", tags=["artifacts"])


def serialize_artifact(artifact: Artifact) -> dict:
    return {
        "id": artifact.id,
        "task_id": artifact.task_id,
        "agent_id": artifact.agent_id,
        "artifact_type": artifact.artifact_type,
        "title": artifact.title,
        "content": artifact.content,
        "version": artifact.version,
        "created_at": artifact.created_at.isoformat(),
    }


@router.get("/{task_id}/artifacts")
def list_artifacts(task_id: str, session: Session = Depends(get_session)) -> list[dict]:
    return [
        serialize_artifact(artifact)
        for artifact in session.exec(select(Artifact).where(Artifact.task_id == task_id).order_by(Artifact.version.desc())).all()
    ]


@router.post("/{task_id}/artifacts", status_code=201)
async def create_artifact(task_id: str, payload: ArtifactCreate, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    existing = session.exec(select(Artifact).where(Artifact.task_id == task_id).order_by(Artifact.version.desc())).first()
    artifact = Artifact(task_id=task_id, version=(existing.version + 1 if existing else 1), **payload.model_dump())
    session.add(artifact)
    feed_event = FeedEvent(
        event_type="doc",
        agent_id=payload.agent_id,
        task_id=task_id,
        message=f"{payload.agent_id} created artifact \"{payload.title}\"",
        details={"task_title": task.title, "artifact_type": payload.artifact_type, "title": payload.title},
    )
    session.add(feed_event)
    session.commit()
    session.refresh(artifact)
    session.refresh(feed_event)
    await broadcaster.broadcast(
        {
            "type": "artifact_created",
            "artifact": serialize_artifact(artifact),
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
    return serialize_artifact(artifact)
