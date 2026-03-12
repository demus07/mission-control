from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FeedEventBase(SQLModel):
    event_type: str
    agent_id: str = Field(foreign_key="agent.id")
    task_id: Optional[str] = Field(default=None, foreign_key="task.id")
    message: str
    details: dict = Field(default_factory=dict, sa_column=Column("metadata", JSON))


class FeedEvent(FeedEventBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class FeedEventRead(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    event_type: str
    agent_id: str
    task_id: Optional[str] = None
    message: str
    metadata: dict = {}
    created_at: datetime
