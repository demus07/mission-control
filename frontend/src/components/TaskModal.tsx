import { type ReactNode, useEffect, useState } from "react";
import { X } from "lucide-react";
import { format } from "date-fns";

import { fetchArtifacts } from "../api/artifacts";
import { createComment } from "../api/comments";
import { useAgentStore } from "../store/agentStore";
import { useTaskStore } from "../store/taskStore";
import type { Artifact, TaskStatus } from "../types";
import { AgentAvatar } from "./AgentAvatar";
import { ArtifactViewer } from "./ArtifactViewer";

const statuses: TaskStatus[] = ["inbox", "assigned", "in_progress", "review", "done"];

export function TaskModal() {
  const { selectedTask, taskModalOpen, closeTask, patchTask, appendComment, deleteTask } = useTaskStore();
  const agents = useAgentStore((state) => state.agents);
  const [comment, setComment] = useState("");
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [artifactsLoading, setArtifactsLoading] = useState(false);
  const [artifactsError, setArtifactsError] = useState<string | null>(null);

  useEffect(() => {
    if (!taskModalOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") closeTask();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [closeTask, taskModalOpen]);

  useEffect(() => {
    if (!taskModalOpen || !selectedTask) {
      setArtifacts([]);
      setArtifactsError(null);
      setArtifactsLoading(false);
      return;
    }

    let cancelled = false;
    setArtifactsLoading(true);
    setArtifactsError(null);

    void fetchArtifacts(selectedTask.id)
      .then((result) => {
        if (cancelled) return;
        setArtifacts(result);
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setArtifacts([]);
        setArtifactsError(error instanceof Error ? error.message : "Failed to load output");
      })
      .finally(() => {
        if (cancelled) return;
        setArtifactsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [selectedTask, taskModalOpen]);

  if (!taskModalOpen || !selectedTask) return null;

  const assignedAgent = agents.find((agent) => agent.id === selectedTask.assigned_to);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#1a1a1a]/45 p-4">
      <div className="max-h-[90vh] w-full max-w-6xl overflow-y-auto rounded-[24px] border border-[var(--border-light)] bg-[var(--bg-main)] p-6 shadow-2xl">
        <div className="mb-4 flex items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <textarea
              rows={2}
              className="w-full resize-none overflow-hidden bg-transparent text-2xl leading-tight font-semibold text-[var(--text-primary)] outline-none"
              value={selectedTask.title}
              onChange={(event) => void patchTask(selectedTask.id, { title: event.target.value })}
              aria-label="Task title"
            />
            <div className="mt-2 flex flex-wrap gap-3 text-xs text-[var(--text-secondary)]">
              <span>Created {format(new Date(selectedTask.created_at), "MMM dd, yyyy HH:mm")}</span>
              <span>Updated {format(new Date(selectedTask.updated_at), "MMM dd, yyyy HH:mm")}</span>
            </div>
          </div>
          <button className="shrink-0 rounded-full border border-[var(--border-medium)] p-2" onClick={closeTask} aria-label="Close task details">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_240px]">
          <div className="min-w-0">
            {artifactsLoading ? (
              <div className="rounded-[20px] border border-[var(--border-light)] bg-white p-5">
                <div className="text-xs font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">Output</div>
                <p className="mt-3 text-sm text-[var(--text-secondary)]">Loading generated output...</p>
              </div>
            ) : artifactsError ? (
              <div className="rounded-[20px] border border-red-200 bg-red-50 p-5">
                <div className="text-xs font-semibold uppercase tracking-[0.12em] text-red-700">Output</div>
                <p className="mt-3 text-sm text-red-700">{artifactsError}</p>
              </div>
            ) : (
              <ArtifactViewer artifacts={artifacts} taskStatus={selectedTask.status} />
            )}
            <label className="mt-6 mb-2 block text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">Description</label>
            <textarea
              className="min-h-40 w-full rounded-2xl border border-[var(--border-light)] bg-white p-4 text-sm outline-none"
              value={selectedTask.description ?? ""}
              onChange={(event) => void patchTask(selectedTask.id, { description: event.target.value })}
            />
            <label className="mt-4 mb-2 block text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">Comments</label>
            <div className="space-y-3">
              {selectedTask.comments.map((entry) => {
                const author = agents.find((agent) => agent.id === entry.agent_id);
                return (
                  <div key={entry.id} className="rounded-2xl border border-[var(--border-light)] bg-white p-3">
                    <div className="mb-2 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <AgentAvatar agent={author} size="sm" />
                        <span className="text-sm font-semibold text-[var(--text-primary)]">{author?.name ?? entry.agent_id}</span>
                      </div>
                      <span className="font-mono text-[10px] text-[var(--text-muted)]">{format(new Date(entry.created_at), "MMM dd HH:mm")}</span>
                    </div>
                    <div className="text-sm text-[var(--text-secondary)]">{entry.content}</div>
                  </div>
                );
              })}
            </div>
            <div className="mt-4 rounded-2xl border border-[var(--border-light)] bg-white p-3">
              <textarea
                className="min-h-24 w-full resize-none bg-transparent text-sm outline-none"
                placeholder="Add comment"
                value={comment}
                onChange={(event) => setComment(event.target.value)}
              />
              <div className="mt-3 flex justify-end">
                <button
                  className="rounded-full bg-[var(--text-primary)] px-4 py-2 text-xs font-semibold tracking-[0.08em] text-white"
                  onClick={async () => {
                    if (!comment.trim() || !assignedAgent) return;
                    const created = await createComment(selectedTask.id, { agent_id: assignedAgent.id, content: comment.trim() });
                    appendComment(selectedTask.id, created);
                    setComment("");
                  }}
                >
                  Submit Comment
                </button>
              </div>
            </div>
          </div>

          <div className="min-w-0 space-y-4">
            <Field label="Status">
              <select
                className="w-full rounded-xl border border-[var(--border-light)] bg-white px-3 py-2 text-sm"
                value={selectedTask.status}
                onChange={(event) => void patchTask(selectedTask.id, { status: event.target.value as TaskStatus })}
              >
                {statuses.map((status) => (
                  <option key={status} value={status}>
                    {status.replace("_", " ")}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Assigned Agent">
              <select
                className="w-full rounded-xl border border-[var(--border-light)] bg-white px-3 py-2 text-sm"
                value={selectedTask.assigned_to ?? ""}
                onChange={(event) => void patchTask(selectedTask.id, { assigned_to: event.target.value })}
              >
                <option value="">Unassigned</option>
                {agents.map((agent) => (
                  <option key={agent.id} value={agent.id}>
                    {agent.name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Priority">
              <button
                className={`rounded-full px-4 py-2 text-sm font-semibold ${selectedTask.priority === 1 ? "bg-red-100 text-red-700" : "bg-stone-200 text-stone-700"}`}
                onClick={() => void patchTask(selectedTask.id, { priority: selectedTask.priority === 1 ? 0 : 1 })}
              >
                {selectedTask.priority === 1 ? "High" : "Normal"}
              </button>
            </Field>
            <Field label="Tags">
              <div className="flex flex-wrap gap-2">
                {selectedTask.tags.map((tag) => (
                  <span key={tag} className="rounded bg-[var(--tag-bg)] px-2 py-1 text-[10px] uppercase tracking-[0.04em] text-[var(--tag-text)]">
                    {tag}
                  </span>
                ))}
              </div>
            </Field>
            <button
              type="button"
              className="w-full rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700 transition hover:bg-red-100"
              onClick={async () => {
                if (!selectedTask) return;
                await deleteTask(selectedTask.id);
                closeTask();
              }}
            >
              Delete Task
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <div className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">{label}</div>
      {children}
    </div>
  );
}
