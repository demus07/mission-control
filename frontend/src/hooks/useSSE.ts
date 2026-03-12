import { useEffect } from "react";

import { useAgentStore } from "../store/agentStore";
import { useFeedStore } from "../store/feedStore";
import { useTaskStore } from "../store/taskStore";
import type { Agent, Artifact, Comment, FeedEvent, Task } from "../types";

const SSE_URL = import.meta.env.VITE_SSE_URL ?? "http://localhost:8000/api/feed/stream";

interface EventEnvelope {
  type: string;
  agent?: Agent;
  task?: Task;
  task_id?: string;
  comment?: Comment;
  artifact?: Artifact;
  feed_event?: FeedEvent;
}

export function useSSE(url: string = SSE_URL) {
  const upsertAgent = useAgentStore((state) => state.upsertAgent);
  const upsertTask = useTaskStore((state) => state.upsertTask);
  const removeTask = useTaskStore((state) => state.removeTask);
  const appendComment = useTaskStore((state) => state.appendComment);
  const appendArtifact = useTaskStore((state) => state.appendArtifact);
  const prependFeedEvent = useFeedStore((state) => state.prependFeedEvent);

  useEffect(() => {
    let source: EventSource | null = null;
    let reconnectTimer = 0;

    const connect = () => {
      source = new EventSource(url);
      source.onmessage = (message) => {
        const payload = JSON.parse(message.data) as EventEnvelope;
        if (payload.type === "ping") return;
        if (payload.agent) upsertAgent(payload.agent);
        if (payload.task) upsertTask(payload.task);
        if (payload.type === "task_deleted" && payload.task_id) removeTask(payload.task_id);
        if (payload.comment) appendComment(payload.comment.task_id, payload.comment);
        if (payload.artifact) appendArtifact(payload.artifact.task_id, payload.artifact);
        if (payload.feed_event) prependFeedEvent(payload.feed_event);
      };
      source.onerror = () => {
        source?.close();
        reconnectTimer = window.setTimeout(connect, 3000);
      };
    };

    connect();
    return () => {
      source?.close();
      window.clearTimeout(reconnectTimer);
    };
  }, [appendArtifact, appendComment, prependFeedEvent, removeTask, upsertAgent, upsertTask, url]);
}
