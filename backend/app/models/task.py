from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel

from app.models.comment import CommentRead


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TaskBase(SQLModel):
    title: str
    description: Optional[str] = None
    status: str = "inbox"
    priority: int = 0
    assigned_to: Optional[str] = Field(default=None, foreign_key="agent.id")
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    position: int = 0
    claimed_by: Optional[str] = Field(default=None, foreign_key="agent.id")
    claimed_at: Optional[datetime] = None
    locked_until: Optional[datetime] = None


class Task(TaskBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class TaskCreate(TaskBase):
    pass


class TaskUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[int] = None
    assigned_to: Optional[str] = None
    tags: Optional[list[str]] = None
    position: Optional[int] = None
    claimed_by: Optional[str] = None
    claimed_at: Optional[datetime] = None
    locked_until: Optional[datetime] = None


class TaskMove(SQLModel):
    status: str
    position: int = 0


class TaskClaim(SQLModel):
    agent_id: str


class TaskRead(TaskBase):
    id: str
    created_at: datetime
    updated_at: datetime


class TaskDetail(TaskRead):
    comments: list[CommentRead] = Field(default_factory=list)
