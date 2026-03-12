import { apiFetch } from "./client";
import type { Task, TaskCreateInput, TaskDetail, TaskStatus, TasksByStatus } from "../types";

export function fetchTasks() {
  return apiFetch<TasksByStatus>("/api/tasks");
}

export function fetchTask(taskId: string) {
  return apiFetch<TaskDetail>(`/api/tasks/${taskId}`);
}

export function updateTask(taskId: string, payload: Partial<Task>) {
  return apiFetch<Task>(`/api/tasks/${taskId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function createTask(payload: TaskCreateInput) {
  return apiFetch<Task>("/api/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteTask(taskId: string) {
  return apiFetch<void>(`/api/tasks/${taskId}`, {
    method: "DELETE",
  });
}

export function moveTask(taskId: string, payload: { status: TaskStatus; position: number }) {
  return apiFetch<Task>(`/api/tasks/${taskId}/move`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
