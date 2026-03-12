import { useAgentStore } from "../store/agentStore";
import { AgentAvatar } from "./AgentAvatar";

const badgeStyles = {
  LEAD: "bg-[var(--badge-lead-bg)] text-[var(--badge-lead-text)]",
  INT: "bg-[var(--badge-int-bg)] text-[var(--badge-int-text)]",
  SPC: "bg-[var(--badge-spc-bg)] text-[var(--badge-spc-text)]",
} as const;

export function AgentSidebar() {
  const { agents, loading, message } = useAgentStore();

  return (
    <aside className="flex w-full max-w-[240px] flex-col border-r border-[var(--border-light)]">
      <div className="flex items-center justify-between px-4 py-4">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--text-primary)]">
          <span className="text-[var(--accent-orange)]">●</span>
          Agents
        </div>
        <div className="rounded-full bg-[#e8e1d7] px-2 py-0.5 text-[11px] text-[var(--text-secondary)]">{agents.length}</div>
      </div>
      {loading ? <SidebarSkeleton /> : null}
      {message ? <div className="px-4 text-sm text-red-600">{message}</div> : null}
      <div className="scrollbar-thin flex-1 overflow-y-auto px-2 pb-4">
        {agents.map((agent) => (
          <button key={agent.id} className="mb-1 flex w-full items-start gap-3 rounded-xl px-2 py-2 text-left transition hover:bg-[#ede8e0]" aria-label={`Agent ${agent.name}`}>
            <AgentAvatar agent={agent} />
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="truncate text-[13px] font-semibold text-[var(--text-primary)]">{agent.name}</span>
                <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${badgeStyles[agent.badge_type]}`}>{agent.badge_type}</span>
              </div>
              <div className="truncate text-xs text-[var(--text-secondary)]">{agent.role}</div>
            </div>
            <div className="mt-1 flex items-center gap-1 text-[10px] font-semibold uppercase tracking-[0.08em] text-emerald-600">
              <span className={`h-2 w-2 rounded-full ${agent.status === "working" ? "live-pulse bg-emerald-500" : agent.status === "idle" ? "bg-amber-400" : "bg-slate-400"}`} />
              {agent.status}
            </div>
          </button>
        ))}
      </div>
    </aside>
  );
}

function SidebarSkeleton() {
  return (
    <div className="px-3">
      {Array.from({ length: 6 }).map((_, index) => (
        <div key={index} className="mb-2 h-14 animate-pulse rounded-xl bg-[#ebe4da]" />
      ))}
    </div>
  );
}
