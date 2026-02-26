"use client";

import { clsx } from "clsx";
import type { AgentMessage } from "@/lib/agui-client";

export function ChatMessage({ message }: { message: AgentMessage }) {
  const isUser = message.role === "user";

  return (
    <div className={clsx("flex gap-3 px-4 py-3", isUser ? "justify-end" : "justify-start")}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--accent)] text-xs font-bold text-white">
          AI
        </div>
      )}
      <div
        className={clsx(
          "max-w-[75%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
          isUser
            ? "bg-[var(--accent)] text-white"
            : "bg-[var(--bg-tertiary)] text-[var(--text-primary)] border border-[var(--border-primary)]",
        )}
      >
        {message.agentName && !isUser && (
          <div className="mb-1 text-xs font-medium text-[var(--accent-hover)]">{message.agentName}</div>
        )}
        <div className="whitespace-pre-wrap">{message.content}</div>
        <div className={clsx("mt-1 text-[10px]", isUser ? "text-indigo-200" : "text-[var(--text-muted)]")}>
          {message.timestamp.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}
        </div>
      </div>
      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--bg-tertiary)] border border-[var(--border-primary)] text-xs font-bold text-[var(--text-secondary)]">
          U
        </div>
      )}
    </div>
  );
}
