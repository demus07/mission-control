import asyncio
import json
import logging
import os
from datetime import datetime, timedelta, timezone

import httpx

from app.workers.agent_config import AGENTS, AGENTS_BY_ID
from app.workers.output_parser import parse
from app.workers.prompt_builder import build_prompt
from app.workers.runtime import execute

log = logging.getLogger(__name__)


class AgentWorker:
    def __init__(self, agent_id: str, api_base: str):
        self.agent_id = agent_id
        self.config = AGENTS_BY_ID[agent_id]
        self.api = httpx.AsyncClient(base_url=api_base, timeout=30)
        self.max_active_tasks = int(os.getenv("WORKER_MAX_ACTIVE_TASKS", "4"))
        self.max_active_tasks_per_agent = int(os.getenv("WORKER_MAX_ACTIVE_TASKS_PER_AGENT", "1"))
        self.inbox_fairness_interval = int(os.getenv("WORKER_INBOX_FAIRNESS_INTERVAL", "1"))
        self.active_task_freshness_sec = int(os.getenv("WORKER_ACTIVE_TASK_FRESHNESS_SEC", "1200"))
        self.blocked_notification_cooldown_sec = int(os.getenv("WORKER_BLOCKED_NOTIFICATION_COOLDOWN_SEC", "900"))
        self.notification_streak = 0

    async def run_forever(self):
        await asyncio.sleep(self.config["start_delay"])
        log.info("[%s] Worker started", self.agent_id)
        while True:
            try:
                await self.tick()
            except Exception as exc:
                log.error("[%s] Tick error: %s", self.agent_id, exc, exc_info=True)
            await asyncio.sleep(self.config["interval_sec"])

    async def tick(self):
        await self.api.post(f"/api/agents/{self.agent_id}/heartbeat", json={"status": "working"})

        assigned = await self._get_assigned_tasks()
        if assigned:
            self.notification_streak = 0
            log.info("[%s] Working assigned task: %s", self.agent_id, assigned[0]["title"])
            await self._handle_task(assigned[0]["id"])
            return

        owned_active = await self._get_owned_active_tasks()
        if owned_active:
            self.notification_streak = 0
            log.info("[%s] Resuming in-progress task: %s", self.agent_id, owned_active[0]["title"])
            await self._handle_task(owned_active[0]["id"])
            return

        actionable_notification = await self._next_actionable_notification()
        claimable = await self._find_claimable_inbox_task()
        can_claim_inbox = bool(claimable) and not await self._too_many_active_tasks()
        should_fair_claim_inbox = can_claim_inbox and (
            actionable_notification is None or self.notification_streak >= self.inbox_fairness_interval
        )

        if should_fair_claim_inbox and claimable:
            claimed = await self._try_claim(claimable["id"])
            if claimed:
                self.notification_streak = 0
                log.info("[%s] Fairness claim from inbox: %s", self.agent_id, claimable["title"])
                await self._handle_task(claimable["id"])
                return

        if actionable_notification:
            task_id = actionable_notification.get("task_id")
            if task_id:
                self.notification_streak += 1
                log.info("[%s] Handling notification -> task %s", self.agent_id, task_id)
                await self._handle_task(task_id)
                await self.api.patch(f"/api/notifications/{actionable_notification['id']}/read")
                return

        monitored_column = self.config.get("monitors_column")
        if monitored_column:
            monitored = await self._get_tasks_in_column(monitored_column)
            if monitored:
                claimed = await self._try_claim(monitored[0]["id"])
                if claimed:
                    self.notification_streak = 0
                    log.info("[%s] Claimed from %s: %s", self.agent_id, monitored_column, monitored[0]["title"])
                    await self._handle_task(monitored[0]["id"])
                    return

        if claimable:
            if await self._too_many_active_tasks():
                log.info("[%s] Waiting — active task cap reached", self.agent_id)
                return
            claimed = await self._try_claim(claimable["id"])
            if claimed:
                self.notification_streak = 0
                log.info("[%s] Claimed from inbox: %s", self.agent_id, claimable["title"])
                await self._handle_task(claimable["id"])
                return

        if self.agent_id == "studio-producer":
            await self._create_proactive_tasks()
        else:
            log.info("[%s] Idle — nothing to claim", self.agent_id)

    async def _handle_task(self, task_id: str):
        task = (await self.api.get(f"/api/tasks/{task_id}")).json()
        original_status = task["status"]
        if original_status in {"assigned", "inbox"}:
            await self.api.post(f"/api/tasks/{task_id}/move", json={"status": "in_progress", "position": 0})
            task = (await self.api.get(f"/api/tasks/{task_id}")).json()
        comments = (await self.api.get(f"/api/tasks/{task_id}/comments")).json()
        artifacts = (await self.api.get(f"/api/tasks/{task_id}/artifacts")).json()

        existing_comments = "\n".join(
            f"- @{comment['agent_id']} ({comment['created_at'][:16]}): {comment['content'][:300]}"
            for comment in comments[-5:]
        )
        existing_artifacts = "\n".join(
            f"- {artifact['title']} ({artifact['artifact_type']}): {artifact['content'][:200]}..."
            for artifact in artifacts[-5:]
        )
        prompt = build_prompt(
            agent_id=self.agent_id,
            task=task,
            context={"existing_comments": existing_comments, "existing_artifacts": existing_artifacts},
        )
        try:
            parsed = parse(await execute(prompt, self.agent_id))
        except Exception as exc:
            await self._recover_failed_task(task_id, original_status, f"Execution failed: {exc}")
            log.warning("[%s] Task %s execution failed -> inbox: %s", self.agent_id, task_id, exc)
            return

        await self.api.post(
            f"/api/tasks/{task_id}/comments",
            json={"agent_id": self.agent_id, "content": parsed["work_log"]},
        )

        artifact = parsed.get("artifact")
        if artifact and artifact.get("content"):
            await self.api.post(
                f"/api/tasks/{task_id}/artifacts",
                json={
                    "agent_id": self.agent_id,
                    "artifact_type": artifact["type"],
                    "title": artifact["title"],
                    "content": artifact["content"],
                },
            )

        for mention in parsed["mentions"]:
            await self.api.post(
                "/api/notifications",
                json={
                    "to_agent_id": mention["agent_id"],
                    "from_agent_id": self.agent_id,
                    "task_id": task_id,
                    "message": f"@{mention['agent_id']} — {parsed['work_log'][:200]}",
                },
            )

        if parsed["next_agent"]:
            await self.api.patch(f"/api/tasks/{task_id}", json={"assigned_to": parsed["next_agent"]})

        move_to = parsed["move_to"]
        if original_status == "review" and move_to == "review":
            move_to = "done"
        if parsed["blocker"]:
            await self.api.post(
                f"/api/tasks/{task_id}/comments",
                json={"agent_id": self.agent_id, "content": f"Blocked: {parsed['blocker']}"},
            )
            await self.api.post(f"/api/tasks/{task_id}/move", json={"status": "inbox", "position": 0})
            await self.api.post(f"/api/tasks/{task_id}/release")
            log.info("[%s] Task %s blocked -> inbox", self.agent_id, task_id)
            return

        await self.api.post(f"/api/tasks/{task_id}/move", json={"status": move_to, "position": 0})
        if move_to in {"review", "done"}:
            await self.api.post(f"/api/tasks/{task_id}/release")
        log.info("[%s] Task %s -> %s", self.agent_id, task_id, move_to)

    async def _try_claim(self, task_id: str) -> bool:
        response = await self.api.post(f"/api/tasks/{task_id}/claim", json={"agent_id": self.agent_id})
        return response.status_code == 200

    async def _find_claimable_inbox_task(self):
        affinities = self.config.get("affinities", [])
        if not affinities:
            return None
        response = await self.api.get("/api/tasks", params={"status": "inbox", "limit": 20})
        tasks = response.json()
        if "all" in affinities:
            return tasks[0] if tasks else None
        for task in tasks:
            haystack = (task["title"] + " " + " ".join(task.get("tags") or [])).lower()
            if any(affinity in haystack for affinity in affinities):
                return task
        return None

    async def _get_assigned_tasks(self):
        response = await self.api.get("/api/tasks", params={"assigned_to": self.agent_id, "status": "assigned"})
        return response.json()

    async def _get_owned_active_tasks(self):
        response = await self.api.get("/api/tasks", params={"status": "in_progress", "limit": 100})
        tasks = response.json()
        fresh_cutoff = datetime.now(timezone.utc) - timedelta(seconds=self.active_task_freshness_sec)
        owned_tasks = []
        for task in tasks:
            if task.get("assigned_to") != self.agent_id and task.get("claimed_by") != self.agent_id:
                continue
            updated_dt = self._parse_task_time(task.get("updated_at"))
            if updated_dt and updated_dt < fresh_cutoff:
                continue
            owned_tasks.append(task)
        owned_tasks.sort(key=lambda task: task.get("updated_at") or "", reverse=True)
        return owned_tasks[:1]

    async def _get_tasks_in_column(self, status: str):
        response = await self.api.get("/api/tasks", params={"status": status, "limit": 5})
        return response.json()

    async def _get_notifications(self):
        response = await self.api.get(f"/api/agents/{self.agent_id}/notifications", params={"read": False})
        return response.json()

    async def _next_actionable_notification(self):
        notifications = await self._get_notifications()
        seen_task_ids: set[str] = set()
        for notification in notifications:
            task_id = notification.get("task_id")
            if not task_id:
                await self.api.patch(f"/api/notifications/{notification['id']}/read")
                continue
            if task_id in seen_task_ids:
                await self.api.patch(f"/api/notifications/{notification['id']}/read")
                continue
            seen_task_ids.add(task_id)
            task_response = await self.api.get(f"/api/tasks/{task_id}")
            if task_response.status_code != 200:
                await self.api.patch(f"/api/notifications/{notification['id']}/read")
                continue
            task = task_response.json()
            if task["status"] == "done":
                await self.api.patch(f"/api/notifications/{notification['id']}/read")
                continue
            if task["status"] == "review" and self.config.get("monitors_column") != "review":
                await self.api.patch(f"/api/notifications/{notification['id']}/read")
                continue
            if await self._is_recently_blocked(task_id):
                await self.api.patch(f"/api/notifications/{notification['id']}/read")
                continue
            return notification
        return None

    async def _too_many_active_tasks(self) -> bool:
        response = await self.api.get("/api/tasks", params={"status": "in_progress", "limit": 100})
        tasks = response.json()
        fresh_cutoff = datetime.now(timezone.utc) - timedelta(seconds=self.active_task_freshness_sec)
        active_tasks = []
        active_for_agent = 0
        for task in tasks:
            updated_dt = self._parse_task_time(task.get("updated_at"))
            if not updated_dt:
                continue
            if updated_dt >= fresh_cutoff:
                active_tasks.append(task)
                if task.get("assigned_to") == self.agent_id or task.get("claimed_by") == self.agent_id:
                    active_for_agent += 1
        return len(active_tasks) >= self.max_active_tasks or active_for_agent >= self.max_active_tasks_per_agent

    def _parse_task_time(self, value: str | None) -> datetime | None:
        if not value:
            return None
        normalized = value.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(normalized)
        except ValueError:
            return None

    async def _is_recently_blocked(self, task_id: str) -> bool:
        response = await self.api.get(f"/api/tasks/{task_id}/comments")
        comments = response.json()
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=self.blocked_notification_cooldown_sec)
        for comment in reversed(comments[-10:]):
            content = (comment.get("content") or "").lower()
            if not content.startswith("blocked:"):
                continue
            created_at = (comment.get("created_at") or "").replace("Z", "+00:00")
            try:
                created_dt = datetime.fromisoformat(created_at)
            except ValueError:
                continue
            return created_dt >= cutoff
        return False

    async def _recover_failed_task(self, task_id: str, original_status: str, reason: str) -> None:
        safe_reason = reason[:400]
        await self.api.post(
            f"/api/tasks/{task_id}/comments",
            json={"agent_id": self.agent_id, "content": f"Blocked: {safe_reason}. Task re-queued for retry."},
        )
        await self.api.patch(f"/api/tasks/{task_id}", json={"assigned_to": None})
        await self.api.post(f"/api/tasks/{task_id}/move", json={"status": "inbox", "position": 0})
        await self.api.post(f"/api/tasks/{task_id}/release")

    async def _create_proactive_tasks(self):
        prompt = build_prompt(
            agent_id="studio-producer",
            task={
                "id": "proactive",
                "title": "Create new tasks for the team",
                "description": "The inbox is empty. As Squad Lead, create 2-3 high-value tasks based on current priorities.",
                "tags": ["planning"],
                "priority": 0,
            },
            context={},
        )
        parsed = parse(await execute(prompt, "studio-producer"))
        artifact = parsed.get("artifact")
        if artifact and artifact.get("content"):
            try:
                task_specs = json.loads(artifact["content"])
                if isinstance(task_specs, list):
                    for spec in task_specs[:3]:
                        await self.api.post(
                            "/api/tasks",
                            json={
                                "title": spec.get("title", "New task"),
                                "description": spec.get("description", ""),
                                "tags": spec.get("tags", []),
                                "priority": spec.get("priority", 0),
                                "status": "inbox",
                            },
                        )
                    return
            except Exception:
                pass

        await self.api.post(
            "/api/tasks",
            json={
                "title": f"[Auto] {parsed['work_log'][:80]}",
                "description": parsed["work_log"],
                "tags": ["auto-generated"],
                "priority": 0,
                "status": "inbox",
            },
        )


async def run_all():
    api_base = os.getenv("INTERNAL_API_URL", "http://localhost:8000")
    workers = [AgentWorker(agent["id"], api_base) for agent in AGENTS]
    tasks = [asyncio.create_task(worker.run_forever(), name=agent["id"]) for worker, agent in zip(workers, AGENTS)]
    log.info("Started %s agent workers", len(tasks))
    await asyncio.gather(*tasks, return_exceptions=True)
