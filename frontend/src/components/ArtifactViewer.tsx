import { useEffect, useMemo, useState } from "react";
import { format } from "date-fns";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { useAgentStore } from "../store/agentStore";
import type { Artifact, TaskStatus } from "../types";
import { AgentAvatar } from "./AgentAvatar";

interface Props {
  artifacts: Artifact[];
  taskStatus: TaskStatus;
}

const META_SECTION_TITLES = new Set([
  "test strategy",
  "strategic framing",
  "strategic framing assumption",
  "recommended testing structure",
  "recommended structure standard",
  "recommended test notes",
  "executive recommendation",
  "final recommendation",
  "shortlist for final review",
  "notes for brand and growth review",
  "approval threshold",
  "reality-based review",
  "status",
  "what is working",
  "what is not yet good enough",
  "specific issues to fix",
  "rewrite targets",
  "reality check verdict",
  "optional alt hooks",
  "soft cta variants",
  "posting notes",
  "why this should work",
  "test hypothesis",
]);

export function ArtifactViewer({ artifacts, taskStatus }: Props) {
  const agents = useAgentStore((state) => state.agents);
  const visibleArtifacts = useMemo(() => selectVisibleArtifacts(artifacts, taskStatus), [artifacts, taskStatus]);
  const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(visibleArtifacts[0]?.id ?? null);
  const primaryArtifact = visibleArtifacts.find((artifact) => artifact.id === selectedArtifactId) ?? visibleArtifacts[0];

  useEffect(() => {
    setSelectedArtifactId(visibleArtifacts[0]?.id ?? null);
  }, [visibleArtifacts]);

  if (!primaryArtifact) {
    return (
      <div className="rounded-[20px] border border-dashed border-[var(--border-medium)] bg-[#fbf8f2] p-5">
        <div className="text-xs font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">Output</div>
        <p className="mt-3 text-sm text-[var(--text-secondary)]">No artifact has been produced for this task yet.</p>
      </div>
    );
  }

  const author = agents.find((agent) => agent.id === primaryArtifact.agent_id);
  const displayContent = taskStatus === "done" ? polishFinalArtifact(primaryArtifact.content) : primaryArtifact.content;

  return (
    <section className="min-w-0 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-secondary)]">
            {taskStatus === "done" ? "Approved Output" : "Output"}
          </div>
          <h3 className="mt-1 break-words text-lg font-semibold text-[var(--text-primary)]">{cleanTitle(primaryArtifact.title)}</h3>
        </div>
        <span className="shrink-0 rounded-full border border-[var(--border-light)] bg-white px-3 py-1 font-mono text-[10px] uppercase tracking-[0.1em] text-[var(--text-secondary)]">
          {taskStatus === "done" ? "Approved" : primaryArtifact.artifact_type.replace("_", " ")} {taskStatus === "done" ? null : `· v${primaryArtifact.version}`}
        </span>
      </div>

      {taskStatus !== "done" && visibleArtifacts.length > 1 ? (
        <div className="flex flex-wrap gap-2">
          {visibleArtifacts.map((artifact) => (
            <button
              key={artifact.id}
              type="button"
              className={`rounded-full border px-3 py-1 text-xs ${artifact.id === primaryArtifact.id ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-white" : "border-[var(--border-light)] bg-white text-[var(--text-secondary)]"}`}
              onClick={() => setSelectedArtifactId(artifact.id)}
            >
              {cleanTitle(artifact.title)}
            </button>
          ))}
        </div>
      ) : null}

      <div className="min-w-0 overflow-hidden rounded-[24px] border border-[var(--border-light)] bg-white shadow-[0_12px_32px_rgba(76,58,34,0.08)]">
        <div className="flex items-center justify-between border-b border-[var(--border-light)] px-5 py-4">
          <div className="flex items-center gap-3">
            <AgentAvatar agent={author} size="sm" />
            <div>
              <div className="text-sm font-semibold text-[var(--text-primary)]">{author?.name ?? primaryArtifact.agent_id}</div>
              <div className="font-mono text-[10px] uppercase tracking-[0.08em] text-[var(--text-muted)]">
                {format(new Date(primaryArtifact.created_at), "MMM dd, yyyy HH:mm")}
              </div>
            </div>
          </div>
        </div>
        <article className="artifact-reader artifact-markdown min-w-0 overflow-x-hidden px-5 py-5">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({ children }) => <h1 className="break-words text-3xl font-semibold text-[var(--text-primary)]">{children}</h1>,
              h2: ({ children }) => <h2 className="break-words text-2xl font-semibold text-[var(--text-primary)]">{children}</h2>,
              h3: ({ children }) => <h3 className="break-words text-lg font-semibold text-[var(--text-primary)]">{children}</h3>,
              p: ({ children }) => <p className="break-words text-[15px] leading-8 text-[var(--text-secondary)]">{children}</p>,
              ul: ({ children }) => <ul className="list-disc space-y-2 pl-5 text-[15px] leading-8 text-[var(--text-secondary)]">{children}</ul>,
              ol: ({ children }) => <ol className="list-decimal space-y-2 pl-5 text-[15px] leading-8 text-[var(--text-secondary)]">{children}</ol>,
              li: ({ children }) => <li className="break-words">{children}</li>,
              strong: ({ children }) => <strong className="font-semibold text-[var(--text-primary)]">{children}</strong>,
              em: ({ children }) => <em className="italic text-[var(--text-primary)]">{children}</em>,
              code: ({ children, className }) =>
                className ? (
                  <code className={className}>{children}</code>
                ) : (
                  <code className="rounded bg-[#f4ede3] px-1.5 py-0.5 font-mono text-[13px] text-[var(--text-primary)]">{children}</code>
                ),
              pre: ({ children }) => (
                <pre className="overflow-x-auto rounded-2xl bg-[#1f1d1a] p-4 text-xs leading-6 text-[#f8f5ef]">
                  {children}
                </pre>
              ),
              blockquote: ({ children }) => (
                <blockquote className="border-l-2 border-[var(--border-medium)] pl-4 text-[15px] leading-8 text-[var(--text-secondary)]">
                  {children}
                </blockquote>
              ),
            }}
          >
            {displayContent}
          </ReactMarkdown>
        </article>
      </div>
    </section>
  );
}

function selectVisibleArtifacts(artifacts: Artifact[], taskStatus: TaskStatus) {
  if (taskStatus !== "done") {
    return artifacts;
  }

  const deliverables = artifacts.filter((artifact) => artifact.artifact_type !== "review");
  if (deliverables.length > 0) {
    return [deliverables[0]];
  }

  return artifacts.slice(0, 1);
}

function cleanTitle(title: string) {
  return title.replace(/\s*\((?:brand-guarded|growth-tested|executive icp|safer hero copy|review).*?\)\s*$/i, "").trim();
}

function polishFinalArtifact(content: string) {
  const normalized = content.replace(/\r\n/g, "\n").trim();
  const withoutMetaSections = stripMetaSections(normalized);

  return withoutMetaSections
    .replace(/^\*\*Thread Draft\*\*\s*\n+/i, "")
    .replace(/^Assumption:.*$/gim, "")
    .replace(/^##?\s*Final Recommendation\s*$/gim, "")
    .replace(/^##?\s*Executive Recommendation\s*$/gim, "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function stripMetaSections(markdown: string) {
  const lines = markdown.split("\n");
  const kept: string[] = [];
  let skipDepth: number | null = null;

  for (const line of lines) {
    const heading = line.match(/^(#{1,6})\s+(.*)$/);

    if (heading) {
      const depth = heading[1].length;
      const title = heading[2].trim().toLowerCase().replace(/[.:]+$/, "");
      if (skipDepth !== null && depth <= skipDepth) {
        skipDepth = null;
      }
      if (META_SECTION_TITLES.has(title)) {
        skipDepth = depth;
        continue;
      }
    }

    if (skipDepth !== null) {
      continue;
    }

    kept.push(line);
  }

  return kept.join("\n");
}
