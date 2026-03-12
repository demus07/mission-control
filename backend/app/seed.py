from __future__ import annotations

from datetime import datetime, timedelta, timezone
from random import choice, randint

from sqlmodel import Session, delete, select

from app.models.agent import Agent
from app.models.artifact import Artifact
from app.models.comment import Comment
from app.models.feed_event import FeedEvent
from app.models.notification import Notification
from app.models.task import Task
from app.workers.agent_config import AGENTS

NOW = datetime.now(timezone.utc)

SEED_TASKS = [
    {"title": "Q1 Blog Content Calendar — 12 Posts with SEO Keywords", "description": "Plan 12 blog posts for Q1. Map each to target keyword, ICP, and publish date.", "tags": ["content", "blog", "editorial", "planning"], "priority": 1, "status": "inbox"},
    {"title": "Competitor Teardown — Zendesk vs Intercom vs Us", "description": "Feature matrix, pricing comparison, positioning gaps. Where can we win?", "tags": ["research", "competitive", "analysis"], "priority": 0, "status": "inbox"},
    {"title": "Twitter Thread — 10 Signs Your Support Team Needs AI", "description": "Viral-worthy thread targeting support leads. Pain-point hooks, soft CTA.", "tags": ["social", "twitter", "thread", "content"], "priority": 0, "status": "inbox"},
    {"title": "User Feedback Synthesis — Last 30 Days Support Tickets", "description": "Top 5 pain points, feature requests, and churn signals from recent tickets.", "tags": ["feedback", "user", "insight", "synthesis"], "priority": 1, "status": "inbox"},
    {"title": "Brand Voice Guidelines — Tone, Vocabulary, Anti-patterns", "description": "Document our brand voice. What we say, what we never say, 10 good/bad examples.", "tags": ["brand", "design", "guidelines", "identity"], "priority": 0, "status": "inbox"},
    {"title": "API Rate Limiting Design — Public API Endpoints", "description": "Rate limiting strategy, thresholds per tier, error codes, client guidance.", "tags": ["backend", "api", "architecture"], "priority": 0, "status": "inbox"},
    {"title": "Homepage Hero Copy — 3 A/B Test Variants", "description": "Three hero copy variants targeting different ICP personas for split testing.", "tags": ["copy", "writing", "content", "growth"], "assigned_to": "content-creator", "status": "assigned"},
    {"title": "Shopify Integration Blog Post — SEO Optimized 1500 Words", "description": "Target keyword: 'AI chatbot for Shopify'. Tutorial format + product CTA.", "tags": ["blog", "content", "seo"], "assigned_to": "content-creator", "status": "in_progress"},
    {"title": "Customer Case Study — Brent & Will (SaaS Founders)", "description": "Two case studies from customer emails. Format: Problem -> Solution -> Results.", "tags": ["content", "case-study", "writing"], "assigned_to": "content-creator", "status": "review"},
]

COMMENT_SNIPPETS = [
    "Pulled the relevant excerpts and added notes for the next draft.",
    "Found stronger voice-of-customer language in the latest call recordings.",
    "Ready for review after tightening the positioning section.",
    "Added missing examples and clarified the edge cases.",
    "Waiting on final approval before moving this to done.",
]


def seed_database(session: Session) -> None:
    if session.exec(select(Agent)).first():
        return

    for model in (Notification, Artifact, Comment, FeedEvent, Task, Agent):
        session.exec(delete(model))
    session.commit()

    agents = [Agent(**{key: value for key, value in agent.items() if key in {"id", "name", "role", "badge_type", "avatar_color", "avatar_emoji"}}, status="working") for agent in AGENTS]
    session.add_all(agents)
    session.commit()

    tasks: list[Task] = []
    status_positions: dict[str, int] = {}
    for spec in SEED_TASKS:
        status = spec["status"]
        position = status_positions.get(status, 0)
        status_positions[status] = position + 1
        task = Task(
            title=spec["title"],
            description=spec["description"],
            status=status,
            assigned_to=spec.get("assigned_to"),
            tags=spec.get("tags", []),
            priority=spec.get("priority", 0),
            position=position,
            created_at=NOW - timedelta(hours=randint(18, 54)),
            updated_at=NOW - timedelta(hours=randint(1, 18)),
        )
        tasks.append(task)
        session.add(task)
    session.commit()

    comments: list[Comment] = []
    feed_events: list[FeedEvent] = []

    for task in tasks:
        actor = next(agent for agent in agents if agent.id == (task.assigned_to or "studio-producer"))
        if task.status in {"assigned", "in_progress", "review"}:
            comment = Comment(
                task_id=task.id,
                agent_id=actor.id,
                content=choice(COMMENT_SNIPPETS),
                created_at=task.updated_at - timedelta(minutes=12),
            )
            comments.append(comment)
            feed_events.append(
                FeedEvent(
                    event_type="comment",
                    agent_id=actor.id,
                    task_id=task.id,
                    message=f"{actor.name} commented on \"{task.title}\"",
                    details={"task_title": task.title, "content": comment.content},
                    created_at=comment.created_at,
                )
            )
        feed_events.append(
            FeedEvent(
                event_type="task_created",
                agent_id=actor.id,
                task_id=task.id,
                message=f"{actor.name} queued \"{task.title}\"",
                details={"task_title": task.title, "status": task.status},
                created_at=task.created_at,
            )
        )

    session.add_all(comments)
    session.add_all(feed_events)
    session.commit()
