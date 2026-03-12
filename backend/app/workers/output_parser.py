import json
import re

from app.workers.agent_config import ALL_AGENT_IDS


def parse(raw_output: str) -> dict:
    text = raw_output.strip()
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if match:
            text = match.group(1)

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {
            "work_log": raw_output[:600],
            "artifact": None,
            "mentions": [],
            "next_agent": None,
            "move_to": "in_progress",
            "needs_review": False,
            "blocker": "Could not parse structured response — raw output preserved in work_log",
        }

    raw_mentions = data.get("mentions") or []
    valid_mentions = [
        mention
        for mention in raw_mentions
        if isinstance(mention, dict) and mention.get("agent_id") in ALL_AGENT_IDS
    ]
    work_log = data.get("work_log") or ""
    for mention in re.findall(r"@([\w-]+)", work_log):
        if mention in ALL_AGENT_IDS and not any(item["agent_id"] == mention for item in valid_mentions):
            valid_mentions.append({"agent_id": mention, "reason": "mentioned in work log"})

    valid_statuses = {"inbox", "assigned", "in_progress", "review", "done"}
    move_to = data.get("move_to", "in_progress")
    if move_to not in valid_statuses:
        move_to = "review" if data.get("needs_review") else "done"

    return {
        "work_log": work_log or "Work completed.",
        "artifact": data.get("artifact"),
        "mentions": valid_mentions,
        "next_agent": data.get("next_agent") if data.get("next_agent") in ALL_AGENT_IDS else None,
        "move_to": move_to,
        "needs_review": bool(data.get("needs_review", True)),
        "blocker": data.get("blocker"),
    }
