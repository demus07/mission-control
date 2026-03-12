from typing import Iterable

from sqlmodel import Session

from app.models.notification import Notification


def create_notifications(
    session: Session,
    *,
    from_agent_id: str,
    task_id: str | None,
    work_log: str,
    mentions: Iterable[dict],
) -> list[Notification]:
    created: list[Notification] = []
    for mention in mentions:
        notification = Notification(
            to_agent_id=mention["agent_id"],
            from_agent_id=from_agent_id,
            task_id=task_id,
            message=f"@{mention['agent_id']} — {mention.get('reason') or work_log[:200]}",
        )
        session.add(notification)
        created.append(notification)
    return created
