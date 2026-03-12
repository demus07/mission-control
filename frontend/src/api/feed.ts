import { apiFetch } from "./client";
import type { AppStats, FeedEvent, FeedStats } from "../types";

export function fetchFeed(params?: { type?: string; agent?: string; limit?: number; offset?: number }) {
  const search = new URLSearchParams();
  if (params?.type && params.type !== "all") search.set("type", params.type);
  if (params?.agent && params.agent !== "all") search.set("agent", params.agent);
  if (params?.limit) search.set("limit", String(params.limit));
  if (params?.offset) search.set("offset", String(params.offset));
  const suffix = search.size ? `?${search.toString()}` : "";
  return apiFetch<FeedEvent[]>(`/api/feed${suffix}`);
}

export function fetchFeedStats() {
  return apiFetch<FeedStats>("/api/feed/stats");
}

export function fetchAppStats() {
  return apiFetch<AppStats>("/api/stats");
}
