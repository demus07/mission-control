from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CommentBase(SQLModel):
    task_id: str = Field(foreign_key="task.id")
    agent_id: str = Field(foreign_key="agent.id")
    content: str


class Comment(CommentBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class CommentCreate(SQLModel):
    agent_id: str
    content: str


class CommentRead(CommentBase):
    id: str
    created_at: datetime
