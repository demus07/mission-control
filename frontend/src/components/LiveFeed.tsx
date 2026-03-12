import { useMemo } from "react";

import { useAgentStore } from "../store/agentStore";
import { useFeedStore } from "../store/feedStore";
import { FeedItem } from "./FeedItem";

const typeOptions = [
  { key: "all", label: "All" },
  { key: "tasks", label: "Tasks" },
  { key: "comment", label: "Comments" },
  { key: "decision", label: "Decisions" },
  { key: "doc", label: "Docs" },
  { key: "agent_status", label: "Status" },
];

export function LiveFeed() {
  const { feed, feedStats, loading, activeType, activeAgent, setFilters } = useFeedStore();
  const agents = useAgentStore((state) => state.agents);
  const filteredAgents = useMemo(() => agents.slice(0, 10), [agents]);

  return (
    <aside className="flex w-full max-w-[280px] flex-col border-l border-[var(--border-light)] px-4 py-4">
      <div className="mb-4 flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.14em] text-[var(--text-primary)]">
        <span className="text-[var(--accent-orange)]">●</span>
        Live Feed
      </div>
      <div className="mb-3 flex flex-wrap gap-2">
        {typeOptions.map((option) => (
          <FilterButton
            key={option.key}
            active={activeType === option.key}
            label={option.key === "tasks" ? `Tasks ${feedStats.tasks}` : option.key === "comment" ? `Comments ${feedStats.comments}` : option.key === "decision" ? `Decisions ${feedStats.decisions}` : option.key === "doc" ? `Docs ${feedStats.docs}` : option.key === "agent_status" ? `Status ${feedStats.status}` : "All"}
            onClick={() => setFilters(option.key, activeAgent)}
          />
        ))}
      </div>
      <div className="mb-4 flex flex-wrap gap-2">
        <FilterButton active={activeAgent === "all"} label="All Agents" onClick={() => setFilters(activeType, "all")} />
        {filteredAgents.map((agent) => (
          <FilterButton key={agent.id} active={activeAgent === agent.id} label={`${agent.name}`} onClick={() => setFilters(activeType, agent.id)} />
        ))}
      </div>
      <div className="scrollbar-thin relative flex-1 space-y-3 overflow-y-auto pr-1">
        {loading ? Array.from({ length: 5 }).map((_, index) => <div key={index} className="h-20 animate-pulse rounded-xl bg-[#ebe4da]" />) : null}
        {feed.map((event) => (
          <FeedItem key={event.id} event={event} />
        ))}
      </div>
      <div className="mt-4 ml-auto flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] font-semibold tracking-[0.1em] text-emerald-700">
        <span className="live-pulse h-2 w-2 rounded-full bg-emerald-500" />
        LIVE
      </div>
    </aside>
  );
}

function FilterButton({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return (
    <button
      className={`rounded-full px-3 py-1 text-[11px] font-medium transition ${active ? "bg-[var(--text-primary)] text-white" : "border border-[var(--border-medium)] bg-white text-[var(--text-secondary)]"}`}
      onClick={onClick}
    >
      {label}
    </button>
  );
}
