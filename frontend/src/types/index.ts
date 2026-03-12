export type AgentStatus = "working" | "idle" | "offline";
export type BadgeType = "LEAD" | "INT" | "SPC";
export type TaskStatus = "inbox" | "assigned" | "in_progress" | "review" | "done";
export type FeedType = "comment" | "task_moved" | "task_created" | "task_updated" | "task_claimed" | "agent_status" | "doc" | "decision";

export interface Agent {
  id: string;
  name: string;
  role: string;
  badge_type: BadgeType;
  avatar_color: string;
  avatar_emoji: string;
  status: AgentStatus;
  last_heartbeat: string | null;
  current_task_id: string | null;
  created_at: string;
}

export interface Comment {
  id: string;
  task_id: string;
  agent_id: string;
  content: string;
  created_at: string;
}

export interface Artifact {
  id: string;
  task_id: string;
  agent_id: string;
  artifact_type: string;
  title: string;
  content: string;
  version: number;
  created_at: string;
}

export interface Task {
  id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: number;
  assigned_to: string | null;
  tags: string[];
  position: number;
  claimed_by?: string | null;
  claimed_at?: string | null;
  locked_until?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCreateInput {
  title: string;
  description?: string;
  status: TaskStatus;
  priority: number;
  assigned_to?: string | null;
  tags: string[];
  position: number;
}

export interface TaskDetail extends Task {
  comments: Comment[];
  artifacts: Artifact[];
}

export interface FeedEvent {
  id: string;
  event_type: FeedType;
  agent_id: string;
  task_id: string | null;
  message: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface FeedStats {
  tasks: number;
  comments: number;
  decisions: number;
  docs: number;
  status: number;
}

export interface AppStats {
  agents_active: number;
  tasks_in_queue: number;
}

export interface TasksByStatus {
  inbox: Task[];
  assigned: Task[];
  in_progress: Task[];
  review: Task[];
  done: Task[];
}

export interface ApiErrorState {
  message: string | null;
}
