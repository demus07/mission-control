import asyncio
import logging
import random
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select

from app.config import get_settings
from app.database import engine
from app.models.agent import Agent
from app.models.artifact import Artifact
from app.models.comment import Comment
from app.models.feed_event import FeedEvent
from app.models.notification import Notification
from app.models.task import Task
from app.realtime import broadcaster
from app.routers import agents, artifacts, comments, feed, notifications, stats, tasks, webhooks
from app.routers.agents import serialize_agent
from app.routers.artifacts import serialize_artifact
from app.routers.comments import serialize_comment
from app.routers.tasks import serialize_task
from app.seed import seed_database

settings = get_settings()
logger = logging.getLogger(__name__)


def run_migrations() -> None:
    if not settings.db_auto_migrate:
        return
    backend_root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=backend_root, check=True)


async def demo_mode_loop() -> None:
    while True:
        await asyncio.sleep(random.randint(15, 30))
        with Session(engine) as session:
            tasks_list = session.exec(select(Task).order_by(Task.updated_at)).all()
            agents_list = session.exec(select(Agent)).all()
            if not tasks_list or not agents_list:
                continue

            action = random.choice(["move", "comment", "artifact", "status"])
            if action == "move":
                task = random.choice([item for item in tasks_list if item.status != "done"] or tasks_list)
                flow = ["inbox", "assigned", "in_progress", "review", "done"]
                next_status = flow[min(flow.index(task.status) + 1, len(flow) - 1)]
                siblings = session.exec(select(Task).where(Task.status == next_status).order_by(Task.position)).all()
                task.status = next_status
                task.position = len(siblings)
                session.add(task)
                feed_event = FeedEvent(
                    event_type="task_moved",
                    agent_id=task.assigned_to or "jarvis",
                    task_id=task.id,
                    message=f"{task.assigned_to or 'jarvis'} moved \"{task.title}\" to {next_status.replace('_', ' ')}",
                    details={"task_title": task.title, "status": next_status},
                )
                session.add(feed_event)
                session.commit()
                session.refresh(feed_event)
                await broadcaster.broadcast(
                    {
                        "type": "task_moved",
                        "task": serialize_task(task),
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
            elif action == "comment":
                task = random.choice(tasks_list)
                agent = random.choice(agents_list)
                comment = Comment(task_id=task.id, agent_id=agent.id, content=random.choice([
                    "Pushed another refinement pass and updated the draft.",
                    "Found stronger evidence to support this claim.",
                    "Ready for handoff after one more QA check.",
                ]))
                session.add(comment)
                feed_event = FeedEvent(
                    event_type="comment",
                    agent_id=agent.id,
                    task_id=task.id,
                    message=f"{agent.name} commented on \"{task.title}\"",
                    details={"task_title": task.title, "content": comment.content},
                )
                session.add(feed_event)
                session.commit()
                session.refresh(comment)
                session.refresh(feed_event)
                await broadcaster.broadcast(
                    {
                        "type": "comment_added",
                        "comment": serialize_comment(comment),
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
            elif action == "artifact":
                task = random.choice(tasks_list)
                agent = random.choice(agents_list)
                artifact = Artifact(
                    task_id=task.id,
                    agent_id=agent.id,
                    artifact_type="brief",
                    title=f"{task.title} brief",
                    content=f"Generated summary for {task.title}",
                )
                session.add(artifact)
                feed_event = FeedEvent(
                    event_type="doc",
                    agent_id=agent.id,
                    task_id=task.id,
                    message=f"{agent.name} created artifact \"{artifact.title}\"",
                    details={"task_title": task.title, "artifact_type": artifact.artifact_type},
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
            else:
                agent = random.choice(agents_list)
                agent.status = random.choice(["working", "idle", "offline"])
                session.add(agent)
                feed_event = FeedEvent(
                    event_type="agent_status",
                    agent_id=agent.id,
                    message=f"{agent.name} is now {agent.status}",
                    details={"status": agent.status},
                )
                session.add(feed_event)
                session.commit()
                session.refresh(feed_event)
                await broadcaster.broadcast(
                    {
                        "type": "agent_status",
                        "agent": serialize_agent(agent),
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


@asynccontextmanager
async def lifespan(_: FastAPI):
    run_migrations()
    with Session(engine) as session:
        seed_database(session)
    demo_task = None
    if settings.demo_mode:
        demo_task = asyncio.create_task(demo_mode_loop())
    try:
        yield
    finally:
        if demo_task:
            demo_task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router)
app.include_router(tasks.router)
app.include_router(comments.router)
app.include_router(artifacts.router)
app.include_router(notifications.router)
app.include_router(feed.router)
app.include_router(stats.router)
app.include_router(webhooks.router)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
