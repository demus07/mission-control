import { apiFetch } from "./client";
import type { Artifact } from "../types";

export function fetchArtifacts(taskId: string) {
  return apiFetch<Artifact[]>(`/api/tasks/${taskId}/artifacts`);
}
