import { apiFetch } from "./client";
import type { Comment } from "../types";

export function fetchComments(taskId: string) {
  return apiFetch<Comment[]>(`/api/tasks/${taskId}/comments`);
}

export function createComment(taskId: string, payload: { agent_id: string; content: string }) {
  return apiFetch<Comment>(`/api/tasks/${taskId}/comments`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
