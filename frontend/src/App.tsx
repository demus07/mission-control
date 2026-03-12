import { useEffect } from "react";

import { AgentSidebar } from "./components/AgentSidebar";
import { Header } from "./components/Header";
import { KanbanBoard } from "./components/KanbanBoard";
import { LiveFeed } from "./components/LiveFeed";
import { TaskModal } from "./components/TaskModal";
import { useSSE } from "./hooks/useSSE";
import { useAgentStore } from "./store/agentStore";
import { useFeedStore } from "./store/feedStore";
import { useTaskStore } from "./store/taskStore";

export default function App() {
  const loadAgents = useAgentStore((state) => state.loadAgents);
  const loadTasks = useTaskStore((state) => state.loadTasks);
  const loadFeed = useFeedStore((state) => state.loadFeed);
  const loadStats = useFeedStore((state) => state.loadStats);

  useSSE();

  useEffect(() => {
    void loadAgents();
    void loadTasks();
    void loadFeed();
    void loadStats();
  }, [loadAgents, loadFeed, loadStats, loadTasks]);

  return (
    <div className="flex h-screen flex-col bg-[var(--bg-main)] text-[var(--text-primary)]">
      <Header />
      <main className="flex min-h-0 flex-1 flex-col xl:flex-row">
        <AgentSidebar />
        <KanbanBoard />
        <LiveFeed />
      </main>
      <TaskModal />
    </div>
  );
}
