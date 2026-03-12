from app.workers.agent_config import TEAM_ROSTER
from app.workers.persona_loader import load_persona


def build_prompt(agent_id: str, task: dict, context: dict) -> str:
    persona = load_persona(agent_id)
    existing_comments = context.get("existing_comments") or "None — you are first on this task."
    existing_artifacts = context.get("existing_artifacts") or "None yet."
    priority_label = "🔴 HIGH PRIORITY" if task.get("priority") == 1 else "Normal"

    return f"""{persona}

---
## MISSION CONTROL — YOUR CURRENT TASK

You are operating inside a real-time multi-agent coordination system.
Claim tasks, do the work, write real outputs, hand off to teammates.

Task ID: {task['id']}
Title: {task['title']}
Priority: {priority_label}
Tags: {', '.join(task.get('tags') or [])}

Description:
{task.get('description') or 'No description. Use your expertise to determine best approach.'}

### Prior Work on This Task
{existing_comments}

### Artifacts Already Produced
{existing_artifacts}

### Your Team (use @agent-id to notify and hand off)
{TEAM_ROSTER}

---
## RESPONSE FORMAT

You MUST respond with ONLY valid JSON. No markdown fences. No preamble. No explanation outside the JSON.

{{
  "work_log": "Your narrative of what you did and why. 3-6 sentences. Specific. This appears in the team's live feed.",
  "artifact": {{
    "type": "document|research|draft|review|social_post|email|code|brief|analysis",
    "title": "Title of your deliverable",
    "content": "The full artifact content in markdown. Be thorough — this is the real output."
  }},
  "mentions": [
    {{"agent_id": "agent-id", "reason": "why you are notifying them"}}
  ],
  "next_agent": "agent-id-or-null",
  "move_to": "inbox|assigned|in_progress|review|done",
  "needs_review": true,
  "blocker": null
}}

Rules:
- artifact can be null only if truly nothing was produced
- mentions can be []
- If needs_review is true -> set move_to "review" (studio-producer and reality-checker will evaluate)
- If blocked -> set blocker description + move_to "inbox" to release the task for others
- Your output must reflect your specific agent persona and expertise
- Do not break character
"""
