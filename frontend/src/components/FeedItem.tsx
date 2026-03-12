import { formatDistanceToNow } from "date-fns";

import { useAgentStore } from "../store/agentStore";
import type { FeedEvent } from "../types";

export function FeedItem({ event }: { event: FeedEvent }) {
  const agent = useAgentStore((state) => state.agents.find((entry) => entry.id === event.agent_id));

  return (
    <div className="feed-enter rounded-xl border border-[var(--border-light)] bg-white/80 p-3 shadow-[0_8px_20px_rgba(76,58,34,0.05)]">
      <div className="flex gap-2 text-[12px] text-[var(--text-primary)]">
        <span className="text-[var(--accent-orange)]">•</span>
        <div>
          <div className="leading-snug">
            <span className="font-semibold" style={{ color: agent?.avatar_color ?? "var(--text-primary)" }}>
              {agent?.name ?? event.agent_id}
            </span>{" "}
            {event.message.replace(`${agent?.name ?? event.agent_id} `, "")}
          </div>
          <div className="mt-2 text-[11px] text-[var(--text-muted)]">
            {agent?.name ?? event.agent_id} · {formatDistanceToNow(new Date(event.created_at), { addSuffix: true })}
          </div>
        </div>
      </div>
    </div>
  );
}
