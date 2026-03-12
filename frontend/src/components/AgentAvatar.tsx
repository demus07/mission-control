import type { Agent } from "../types";

interface Props {
  agent?: Agent;
  size?: "sm" | "md";
}

export function AgentAvatar({ agent, size = "md" }: Props) {
  const className = size === "sm" ? "h-5 w-5 text-[11px]" : "h-10 w-10 text-lg";
  return (
    <div
      className={`${className} flex items-center justify-center rounded-md shadow-sm`}
      style={{ backgroundColor: agent?.avatar_color ?? "#d6cbbd" }}
      aria-hidden="true"
    >
      {agent?.avatar_emoji ?? "•"}
    </div>
  );
}
