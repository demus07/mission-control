import { useState } from "react";
import { useDroppable } from "@dnd-kit/core";
import { Plus, X } from "lucide-react";

import { TaskCard } from "./TaskCard";
import type { Task, TaskStatus } from "../types";

interface Props {
  title: string;
  status: TaskStatus;
  tasks: Task[];
  dotClassName: string;
  onTaskClick: (taskId: string) => void;
  onCreateTask?: (payload: { title: string; description: string; tags: string[]; priority: number }) => Promise<void>;
}

export function KanbanColumn({ title, status, tasks, dotClassName, onTaskClick, onCreateTask }: Props) {
  const { setNodeRef, isOver } = useDroppable({ id: status, data: { status } });
  const [composerOpen, setComposerOpen] = useState(false);
  const [titleValue, setTitleValue] = useState("");
  const [descriptionValue, setDescriptionValue] = useState("");
  const [tagsValue, setTagsValue] = useState("");
  const [priority, setPriority] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canCreate = status === "inbox" && onCreateTask;

  return (
    <div className="flex h-full w-[220px] min-w-[220px] flex-col">
      <div className="mb-3 flex items-center gap-2 px-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">
        <span className={`h-2.5 w-2.5 rounded-full ${dotClassName}`} />
        {title}
        <span className="rounded-full bg-[#e8e1d7] px-2 py-0.5 text-[10px]">{tasks.length}</span>
      </div>
      <div ref={setNodeRef} className={`scrollbar-thin flex-1 space-y-3 overflow-y-auto rounded-2xl p-1 transition ${isOver ? "bg-[#efe7db]" : ""}`}>
        {canCreate ? (
          composerOpen ? (
            <div className="rounded-[14px] border border-[var(--border-light)] bg-white p-3 shadow-[0_8px_24px_rgba(76,58,34,0.06)]">
              <div className="mb-3 flex items-center justify-between">
                <div className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">New Task</div>
                <button type="button" className="rounded-full border border-[var(--border-light)] p-1 text-[var(--text-secondary)]" onClick={() => setComposerOpen(false)} aria-label="Close task composer">
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
              <div className="space-y-2.5">
                <input
                  className="w-full rounded-xl border border-[var(--border-light)] bg-[#fcfaf6] px-3 py-2 text-[12px] outline-none"
                  placeholder="Task title"
                  value={titleValue}
                  onChange={(event) => setTitleValue(event.target.value)}
                />
                <textarea
                  className="min-h-20 w-full resize-none rounded-xl border border-[var(--border-light)] bg-[#fcfaf6] px-3 py-2 text-[12px] outline-none"
                  placeholder="What should the agent produce?"
                  value={descriptionValue}
                  onChange={(event) => setDescriptionValue(event.target.value)}
                />
                <input
                  className="w-full rounded-xl border border-[var(--border-light)] bg-[#fcfaf6] px-3 py-2 text-[12px] outline-none"
                  placeholder="Tags, comma separated"
                  value={tagsValue}
                  onChange={(event) => setTagsValue(event.target.value)}
                />
                <div className="flex items-center justify-between gap-2">
                  <button
                    type="button"
                    className={`rounded-full px-3 py-1.5 text-[11px] font-semibold ${priority === 1 ? "bg-red-100 text-red-700" : "bg-stone-200 text-stone-700"}`}
                    onClick={() => setPriority(priority === 1 ? 0 : 1)}
                  >
                    {priority === 1 ? "High Priority" : "Normal Priority"}
                  </button>
                  <button
                    type="button"
                    className="rounded-full bg-[var(--text-primary)] px-3 py-1.5 text-[11px] font-semibold tracking-[0.08em] text-white disabled:opacity-50"
                    disabled={submitting || !titleValue.trim()}
                    onClick={async () => {
                      if (!onCreateTask || !titleValue.trim()) return;
                      setSubmitting(true);
                      setError(null);
                      try {
                        await onCreateTask({
                          title: titleValue.trim(),
                          description: descriptionValue.trim(),
                          tags: tagsValue.split(",").map((tag) => tag.trim()).filter(Boolean),
                          priority,
                        });
                        setTitleValue("");
                        setDescriptionValue("");
                        setTagsValue("");
                        setPriority(0);
                        setComposerOpen(false);
                      } catch (createError) {
                        setError(createError instanceof Error ? createError.message : "Failed to create task");
                      } finally {
                        setSubmitting(false);
                      }
                    }}
                  >
                    {submitting ? "Creating..." : "Create"}
                  </button>
                </div>
                {error ? <div className="text-[11px] text-red-700">{error}</div> : null}
              </div>
            </div>
          ) : (
            <button
              type="button"
              className="flex w-full items-center justify-center gap-2 rounded-[12px] border border-dashed border-[var(--border-medium)] bg-white/70 px-3 py-3 text-[12px] font-semibold text-[var(--text-secondary)] transition hover:bg-white"
              onClick={() => setComposerOpen(true)}
            >
              <Plus className="h-3.5 w-3.5" />
              New Task
            </button>
          )
        ) : null}
        {tasks.length === 0 ? (
          <div className="rounded-[12px] border border-dashed border-[var(--border-medium)] bg-white/50 p-4 text-center text-xs text-[var(--text-muted)]">
            No missions in this lane.
          </div>
        ) : null}
        {tasks.map((task) => (
          <TaskCard key={task.id} task={task} onClick={() => onTaskClick(task.id)} />
        ))}
      </div>
    </div>
  );
}
