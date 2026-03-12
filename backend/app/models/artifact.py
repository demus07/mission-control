from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ArtifactBase(SQLModel):
    task_id: str = Field(foreign_key="task.id", index=True)
    agent_id: str = Field(foreign_key="agent.id")
    artifact_type: str
    title: str
    content: str
    version: int = 1


class Artifact(ArtifactBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class ArtifactCreate(SQLModel):
    agent_id: str
    artifact_type: str
    title: str
    content: str


class ArtifactRead(ArtifactBase):
    id: str
    created_at: datetime
