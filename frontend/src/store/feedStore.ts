import { create } from "zustand";

import { fetchAppStats, fetchFeed, fetchFeedStats } from "../api/feed";
import type { ApiErrorState, AppStats, FeedEvent, FeedStats } from "../types";

interface FeedStore extends ApiErrorState {
  feed: FeedEvent[];
  feedStats: FeedStats;
  appStats: AppStats;
  loading: boolean;
  activeType: string;
  activeAgent: string;
  loadFeed: () => Promise<void>;
  loadStats: () => Promise<void>;
  setFilters: (type: string, agent: string) => Promise<void>;
  prependFeedEvent: (event: FeedEvent) => void;
}

export const useFeedStore = create<FeedStore>((set, get) => ({
  feed: [],
  feedStats: { tasks: 0, comments: 0, decisions: 0, docs: 0, status: 0 },
  appStats: { agents_active: 0, tasks_in_queue: 0 },
  loading: true,
  activeType: "all",
  activeAgent: "all",
  message: null,
  async loadFeed() {
    set({ loading: true, message: null });
    try {
      const { activeType, activeAgent } = get();
      const feed = await fetchFeed({ type: activeType, agent: activeAgent, limit: 100 });
      set({ feed, loading: false });
    } catch (error) {
      set({ message: error instanceof Error ? error.message : "Failed to load feed", loading: false });
    }
  },
  async loadStats() {
    try {
      const [feedStats, appStats] = await Promise.all([fetchFeedStats(), fetchAppStats()]);
      set({ feedStats, appStats });
    } catch (error) {
      set({ message: error instanceof Error ? error.message : "Failed to load stats" });
    }
  },
  async setFilters(type, agent) {
    set({ activeType: type, activeAgent: agent });
    await get().loadFeed();
  },
  prependFeedEvent(event) {
    set((state) => ({ feed: [event, ...state.feed].slice(0, 100) }));
    void get().loadStats();
  },
}));
