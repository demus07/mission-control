import { BookOpen, ChevronDown } from "lucide-react";
import { format } from "date-fns";

import { useClock } from "../hooks/useClock";
import { useFeedStore } from "../store/feedStore";

const workspaceName = import.meta.env.VITE_WORKSPACE_NAME ?? "SiteGPT";

export function Header() {
  const time = useClock();
  const { appStats } = useFeedStore();

  return (
    <header className="flex h-[52px] items-center justify-between border-b border-[var(--border-light)] px-5">
      <div className="flex items-center gap-3">
        <div className="font-mono text-[14px] font-bold tracking-[0.1em] text-[var(--text-primary)]">◇ MISSION CONTROL</div>
        <button className="flex items-center gap-1 rounded-full border border-[var(--border-medium)] bg-white px-3 py-1 text-xs font-medium text-[var(--text-primary)]" aria-label="Workspace selector">
          {workspaceName}
          <ChevronDown className="h-3 w-3" />
        </button>
      </div>
      <div className="hidden items-center gap-8 md:flex">
        <StatBlock value={appStats.agents_active} label="AGENTS ACTIVE" />
        <StatBlock value={appStats.tasks_in_queue} label="TASKS IN QUEUE" />
      </div>
      <div className="flex items-center gap-3">
        <button className="flex items-center gap-2 rounded-full border border-[var(--border-medium)] bg-white px-3 py-1 text-xs font-medium text-[var(--text-primary)]">
          <BookOpen className="h-3.5 w-3.5" />
          Docs
        </button>
        <div className="font-mono text-right text-[13px] leading-tight text-[var(--text-primary)]">
          <div>{format(time, "HH:mm:ss")}</div>
          <div className="text-[10px] uppercase tracking-[0.15em] text-[var(--text-muted)]">{format(time, "EEE, MMM dd")}</div>
        </div>
        <div className="flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] font-semibold tracking-[0.12em] text-emerald-700">
          <span className="live-pulse h-2 w-2 rounded-full bg-[var(--accent-green)]" />
          ONLINE
        </div>
      </div>
    </header>
  );
}

function StatBlock({ value, label }: { value: number; label: string }) {
  return (
    <div>
      <div className="font-mono text-[28px] font-bold leading-none text-[var(--text-primary)]">{value}</div>
      <div className="mt-1 text-[9px] tracking-[0.15em] text-[var(--text-muted)]">{label}</div>
    </div>
  );
}
