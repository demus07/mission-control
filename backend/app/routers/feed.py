import asyncio
import json
from collections import Counter

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from app.database import get_session
from app.models.feed_event import FeedEvent, FeedEventRead
from app.realtime import broadcaster

router = APIRouter(prefix="/api/feed", tags=["feed"])


def serialize_feed_event(event: FeedEvent) -> FeedEventRead:
    return FeedEventRead(
        id=event.id,
        event_type=event.event_type,
        agent_id=event.agent_id,
        task_id=event.task_id,
        message=event.message,
        metadata=event.details,
        created_at=event.created_at,
    )


@router.get("")
def list_feed(
    type: str | None = Query(default=None),
    agent: str | None = Query(default=None),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> list[FeedEventRead]:
    query = select(FeedEvent)
    if type:
        if type == "tasks":
            query = query.where(FeedEvent.event_type.in_(["task_created", "task_moved", "task_updated"]))
        else:
            query = query.where(FeedEvent.event_type == type)
    if agent:
        query = query.where(FeedEvent.agent_id == agent)
    events = session.exec(query.order_by(FeedEvent.created_at.desc()).offset(offset).limit(limit)).all()
    return [serialize_feed_event(event) for event in events]


@router.get("/stats")
def feed_stats(session: Session = Depends(get_session)) -> dict[str, int]:
    events = session.exec(select(FeedEvent.event_type)).all()
    counts = Counter(events)
    return {
        "tasks": counts.get("task_created", 0) + counts.get("task_moved", 0) + counts.get("task_updated", 0) + counts.get("task_claimed", 0),
        "comments": counts.get("comment", 0),
        "decisions": counts.get("decision", 0),
        "docs": counts.get("doc", 0),
        "status": counts.get("agent_status", 0),
    }


@router.get("/stream")
async def stream(request: Request) -> StreamingResponse:
    queue = await broadcaster.subscribe()

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    yield 'data: {"type":"ping"}\n\n'
        finally:
            await broadcaster.unsubscribe(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
