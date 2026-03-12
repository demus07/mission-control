import { create } from "zustand";

import { fetchArtifacts } from "../api/artifacts";
import { createTask, deleteTask, fetchTask, fetchTasks, moveTask, updateTask } from "../api/tasks";
import type { ApiErrorState, Artifact, Comment, Task, TaskCreateInput, TaskDetail, TaskStatus, TasksByStatus } from "../types";

const emptyTasks: TasksByStatus = {
  inbox: [],
  assigned: [],
  in_progress: [],
  review: [],
  done: [],
};

function sortByPosition(tasks: Task[]) {
  return [...tasks].sort((left, right) => left.position - right.position);
}

function mapStatuses(tasksByStatus: TasksByStatus, mapper: (status: TaskStatus, tasks: Task[]) => Task[]): TasksByStatus {
  return {
    inbox: mapper("inbox", tasksByStatus.inbox),
    assigned: mapper("assigned", tasksByStatus.assigned),
    in_progress: mapper("in_progress", tasksByStatus.in_progress),
    review: mapper("review", tasksByStatus.review),
    done: mapper("done", tasksByStatus.done),
  };
}

interface TaskStore extends ApiErrorState {
  tasksByStatus: TasksByStatus;
  loading: boolean;
  selectedTask: TaskDetail | null;
  taskModalOpen: boolean;
  loadTasks: () => Promise<void>;
  openTask: (taskId: string) => Promise<void>;
  closeTask: () => void;
  patchTask: (taskId: string, payload: Partial<Task>) => Promise<void>;
  createTask: (payload: TaskCreateInput) => Promise<Task>;
  deleteTask: (taskId: string) => Promise<void>;
  optimisticMove: (taskId: string, status: TaskStatus, position: number) => Promise<void>;
  upsertTask: (task: Task) => void;
  removeTask: (taskId: string) => void;
  appendComment: (taskId: string, comment: Comment) => void;
  appendArtifact: (taskId: string, artifact: Artifact) => void;
}

export const useTaskStore = create<TaskStore>((set, get) => ({
  tasksByStatus: emptyTasks,
  loading: true,
  selectedTask: null,
  taskModalOpen: false,
  message: null,
  async loadTasks() {
    set({ loading: true, message: null });
    try {
      const tasksByStatus = await fetchTasks();
      const normalized = mapStatuses(tasksByStatus, (_status, tasks) => sortByPosition(tasks));
      set({ tasksByStatus: normalized, loading: false });
    } catch (error) {
      set({ message: error instanceof Error ? error.message : "Failed to load tasks", loading: false });
    }
  },
  async openTask(taskId) {
    set({ taskModalOpen: true, message: null });
    try {
      const [task, artifacts] = await Promise.all([fetchTask(taskId), fetchArtifacts(taskId)]);
      const selectedTask: TaskDetail = { ...task, artifacts };
      set({ selectedTask });
    } catch (error) {
      set({ message: error instanceof Error ? error.message : "Failed to load task details" });
    }
  },
  closeTask() {
    set({ taskModalOpen: false, selectedTask: null });
  },
  async patchTask(taskId, payload) {
    const updated = await updateTask(taskId, payload);
    get().upsertTask(updated);
    if (get().selectedTask?.id === taskId) {
      const [task, artifacts] = await Promise.all([fetchTask(taskId), fetchArtifacts(taskId)]);
      const selectedTask: TaskDetail = { ...task, artifacts };
      set({ selectedTask });
    }
  },
  async createTask(payload) {
    const created = await createTask(payload);
    get().upsertTask(created);
    return created;
  },
  async deleteTask(taskId) {
    await deleteTask(taskId);
    get().removeTask(taskId);
  },
  async optimisticMove(taskId, status, position) {
    const previous = get().tasksByStatus;
    const current = mapStatuses(previous, (_status, tasks) => [...tasks]);
    let movingTask: Task | null = null;

    for (const key of Object.keys(current) as TaskStatus[]) {
      current[key] = current[key].filter((task) => {
        if (task.id === taskId) {
          movingTask = { ...task, status, position };
          return false;
        }
        return true;
      });
      current[key] = current[key].map((task, index) => ({ ...task, position: index }));
    }

    if (!movingTask) return;
    current[status].splice(position, 0, movingTask);
    current[status] = current[status].map((task, index) => ({ ...task, position: index }));
    set({ tasksByStatus: current });

    try {
      const updated = await moveTask(taskId, { status, position });
      get().upsertTask(updated);
    } catch (error) {
      set({ tasksByStatus: previous, message: error instanceof Error ? error.message : "Move failed" });
    }
  },
  upsertTask(task) {
    set((state) => {
      const next = mapStatuses(state.tasksByStatus, (_status, tasks) =>
        tasks.filter((entry: Task) => entry.id !== task.id),
      );
      next[task.status].push(task);
      for (const key of Object.keys(next) as TaskStatus[]) {
        next[key] = sortByPosition(next[key]);
      }

      const selectedTask =
        state.selectedTask?.id === task.id ? { ...state.selectedTask, ...task } : state.selectedTask;
      return { tasksByStatus: next, selectedTask };
    });
  },
  removeTask(taskId) {
    set((state) => {
      const next = mapStatuses(state.tasksByStatus, (_status, tasks) => tasks.filter((task) => task.id !== taskId));
      for (const key of Object.keys(next) as TaskStatus[]) {
        next[key] = sortByPosition(next[key].map((task, index) => ({ ...task, position: index })));
      }
      return {
        tasksByStatus: next,
        selectedTask: state.selectedTask?.id === taskId ? null : state.selectedTask,
        taskModalOpen: state.selectedTask?.id === taskId ? false : state.taskModalOpen,
      };
    });
  },
  appendComment(taskId, comment) {
    set((state) => {
      if (!state.selectedTask || state.selectedTask.id !== taskId) {
        return state;
      }
      return {
        selectedTask: {
          ...state.selectedTask,
          comments: [...state.selectedTask.comments, comment],
        },
      };
    });
  },
  appendArtifact(taskId, artifact) {
    set((state) => {
      if (!state.selectedTask || state.selectedTask.id !== taskId) {
        return state;
      }
      const existing = state.selectedTask.artifacts.filter((entry) => entry.id !== artifact.id);
      return {
        selectedTask: {
          ...state.selectedTask,
          artifacts: [artifact, ...existing].sort((left, right) => right.version - left.version),
        },
      };
    });
  },
}));
