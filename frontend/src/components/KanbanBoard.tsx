import { useMemo, useState } from "react";
import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";

import { useTaskStore } from "../store/taskStore";
import { KanbanColumn } from "./KanbanColumn";
import { TaskCard } from "./TaskCard";
import type { Task, TaskStatus } from "../types";

const columnMeta: Array<{ status: TaskStatus; label: string; dotClassName: string }> = [
  { status: "inbox", label: "Inbox", dotClassName: "bg-[var(--accent-orange)]" },
  { status: "assigned", label: "Assigned", dotClassName: "bg-[var(--accent-orange)]" },
  { status: "in_progress", label: "In Progress", dotClassName: "bg-[var(--accent-green)]" },
  { status: "review", label: "Review", dotClassName: "bg-[var(--accent-orange)]" },
  { status: "done", label: "Done", dotClassName: "bg-slate-300" },
];

export function KanbanBoard() {
  const { tasksByStatus, loading, openTask, optimisticMove, createTask } = useTaskStore();
  const [activeTask, setActiveTask] = useState<Task | null>(null);
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 8,
      },
    }),
    useSensor(KeyboardSensor),
  );

  const urgentCount = useMemo(
    () => Object.values(tasksByStatus).flat().filter((task) => task.priority === 1).length,
    [tasksByStatus],
  );
  const totalTasks = useMemo(() => Object.values(tasksByStatus).flat().length, [tasksByStatus]);

  const handleDragStart = (event: DragStartEvent) => {
    setActiveTask((event.active.data.current?.task as Task | undefined) ?? null);
  };

  const handleDragEnd = async (event: DragEndEvent) => {
    const task = event.active.data.current?.task as Task | undefined;
    const overStatus = event.over?.id as TaskStatus | undefined;
    setActiveTask(null);
    if (!task || !overStatus) return;
    const targetPosition = tasksByStatus[overStatus].length;
    await optimisticMove(task.id, overStatus, targetPosition);
  };

  const handleCreateInboxTask = async (payload: { title: string; description: string; tags: string[]; priority: number }) => {
    await createTask({
      title: payload.title,
      description: payload.description,
      tags: payload.tags,
      priority: payload.priority,
      status: "inbox",
      position: tasksByStatus.inbox.length,
      assigned_to: null,
    });
  };

  return (
    <section className="flex min-w-0 flex-1 flex-col px-4 py-4">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.14em] text-[var(--text-primary)]">
          <span className="text-[var(--accent-orange)]">●</span>
          Mission Queue
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="rounded-full bg-[#f8dfc8] px-3 py-1 font-semibold text-[#ad4f13]">🔥 {urgentCount}</span>
          <span className="rounded-full border border-[var(--border-medium)] px-3 py-1 text-[var(--text-secondary)]">{totalTasks} active</span>
        </div>
      </div>
      {loading ? <BoardSkeleton /> : null}
      <DndContext sensors={sensors} onDragStart={handleDragStart} onDragEnd={handleDragEnd}>
        <div className="flex min-h-0 flex-1 gap-3 overflow-x-auto pb-2">
          {columnMeta.map((column) => (
            <KanbanColumn
              key={column.status}
              status={column.status}
              title={column.label}
              dotClassName={column.dotClassName}
              tasks={tasksByStatus[column.status]}
              onTaskClick={openTask}
              onCreateTask={column.status === "inbox" ? handleCreateInboxTask : undefined}
            />
          ))}
        </div>
        <DragOverlay>{activeTask ? <TaskCard task={activeTask} overlay /> : null}</DragOverlay>
      </DndContext>
    </section>
  );
}

function BoardSkeleton() {
  return (
    <div className="mb-4 flex gap-3">
      {Array.from({ length: 5 }).map((_, index) => (
        <div key={index} className="h-40 w-[220px] animate-pulse rounded-2xl bg-[#ebe4da]" />
      ))}
    </div>
  );
}
