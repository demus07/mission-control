import { formatDistanceToNowStrict } from "date-fns";
import { useDraggable } from "@dnd-kit/core";
import { CSS } from "@dnd-kit/utilities";

import { useAgentStore } from "../store/agentStore";
import { AgentAvatar } from "./AgentAvatar";
import type { Task } from "../types";

interface Props {
  task: Task;
  overlay?: boolean;
  onClick?: () => void;
}

export function TaskCard({ task, overlay = false, onClick }: Props) {
  const agent = useAgentStore((state) => state.agents.find((entry) => entry.id === task.assigned_to));
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({ id: task.id, data: { task } });

  const style = {
    transform: CSS.Translate.toString(transform),
  };

  return (
    <button
      ref={setNodeRef}
      style={style}
      className={`w-full rounded-[12px] border border-[var(--border-light)] bg-[var(--bg-card)] p-3 text-left shadow-[0_8px_24px_rgba(76,58,34,0.06)] transition hover:-translate-y-px hover:shadow-[0_12px_28px_rgba(76,58,34,0.12)] ${task.priority === 1 ? "border-l-[3px] border-l-[var(--accent-red)]" : ""} ${overlay || isDragging ? "opacity-85 shadow-[0_18px_40px_rgba(76,58,34,0.18)]" : ""}`}
      onClick={onClick}
      {...listeners}
      {...attributes}
      aria-label={`Task ${task.title}`}
    >
      <div className="mb-2 flex items-start gap-2">
        <span className={`mt-0.5 text-sm ${task.priority === 1 ? "text-[var(--accent-red)]" : "text-[var(--accent-orange)]"}`}>↑</span>
        <div className="line-clamp-2 text-[13px] font-semibold text-[var(--text-primary)]">{task.title}</div>
      </div>
      <div className="line-clamp-2 min-h-10 text-[12px] text-[var(--text-secondary)]">{task.description ?? "No description yet."}</div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {task.tags.map((tag) => (
          <span key={tag} className="rounded bg-[var(--tag-bg)] px-2 py-1 text-[10px] font-medium uppercase tracking-[0.04em] text-[var(--tag-text)]">
            {tag}
          </span>
        ))}
      </div>
      <div className="mt-4 flex items-center justify-between">
        <div className="flex items-center gap-2 text-[12px] text-[var(--text-primary)]">
          <AgentAvatar agent={agent} size="sm" />
          <span>{agent?.name ?? "Unassigned"}</span>
        </div>
        <div className="font-mono text-[10px] text-[var(--text-muted)]">{formatDistanceToNowStrict(new Date(task.updated_at), { addSuffix: true })}</div>
      </div>
    </button>
  );
}
