import { apiFetch } from "./client";
import type { Agent } from "../types";

export function fetchAgents() {
  return apiFetch<Agent[]>("/api/agents");
}

export function updateAgent(agentId: string, payload: Partial<Agent>) {
  return apiFetch<Agent>(`/api/agents/${agentId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
