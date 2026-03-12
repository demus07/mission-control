import { create } from "zustand";

import { fetchAgents } from "../api/agents";
import type { Agent, ApiErrorState } from "../types";

interface AgentStore extends ApiErrorState {
  agents: Agent[];
  loading: boolean;
  loadAgents: () => Promise<void>;
  upsertAgent: (agent: Agent) => void;
}

export const useAgentStore = create<AgentStore>((set) => ({
  agents: [],
  loading: true,
  message: null,
  async loadAgents() {
    set({ loading: true, message: null });
    try {
      const agents = await fetchAgents();
      set({ agents, loading: false });
    } catch (error) {
      set({ message: error instanceof Error ? error.message : "Failed to load agents", loading: false });
    }
  },
  upsertAgent(agent) {
    set((state) => {
      const next = [...state.agents];
      const index = next.findIndex((entry) => entry.id === agent.id);
      if (index >= 0) {
        next[index] = agent;
      } else {
        next.push(agent);
      }
      next.sort((left, right) => left.name.localeCompare(right.name));
      return { agents: next };
    });
  },
}));
