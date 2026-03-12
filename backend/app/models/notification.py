from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class NotificationBase(SQLModel):
    to_agent_id: str = Field(foreign_key="agent.id", index=True)
    from_agent_id: str = Field(foreign_key="agent.id")
    task_id: Optional[str] = Field(default=None, foreign_key="task.id")
    message: str
    read: bool = False


class Notification(NotificationBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class NotificationCreate(SQLModel):
    to_agent_id: str
    from_agent_id: str
    task_id: Optional[str] = None
    message: str


class NotificationRead(NotificationBase):
    id: str
    created_at: datetime
