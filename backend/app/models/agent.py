from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AgentBase(SQLModel):
    name: str
    role: str
    badge_type: str
    avatar_color: str
    avatar_emoji: str
    status: str = "working"
    last_heartbeat: Optional[datetime] = None
    current_task_id: Optional[str] = Field(default=None, foreign_key="task.id")


class Agent(AgentBase, table=True):
    id: str = Field(primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class AgentCreate(AgentBase):
    id: str


class AgentUpdate(SQLModel):
    name: Optional[str] = None
    role: Optional[str] = None
    badge_type: Optional[str] = None
    avatar_color: Optional[str] = None
    avatar_emoji: Optional[str] = None
    status: Optional[str] = None
    current_task_id: Optional[str] = None


class AgentRead(AgentBase):
    id: str
    created_at: datetime


class HeartbeatPayload(SQLModel):
    status: str = "working"
    soul_hash: Optional[str] = None
    current_task_id: Optional[str] = None
