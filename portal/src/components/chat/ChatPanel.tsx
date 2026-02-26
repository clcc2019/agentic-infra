"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { ChatMessage } from "./ChatMessage";
import { ChatInput } from "./ChatInput";
import type { AgentMessage } from "@/lib/agui-client";

const AGENT_OS_URL = process.env.NEXT_PUBLIC_AGENT_OS_URL || "http://localhost:8000";

interface ChatPanelProps {
  activeTarget: string;
  targetName: string;
}

export function ChatPanel({ activeTarget, targetName }: ChatPanelProps) {
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId] = useState(() => crypto.randomUUID());
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = useCallback(
    async (content: string) => {
      const userMsg: AgentMessage = {
        id: crypto.randomUUID(),
        role: "user",
        content,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsStreaming(true);

      const assistantMsg: AgentMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: "",
        timestamp: new Date(),
        agentName: targetName,
      };
      setMessages((prev) => [...prev, assistantMsg]);

      try {
        const isTeam = activeTarget.endsWith("-team");
        const endpoint = isTeam ? "teams" : "agents";

        const response = await fetch(`${AGENT_OS_URL}/${endpoint}/${activeTarget}/runs`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: content,
            session_id: sessionId,
            stream: true,
          }),
        });

        if (!response.ok) {
          throw new Error(`Request failed: ${response.status}`);
        }

        const reader = response.body?.getReader();
        const decoder = new TextDecoder();

        if (reader) {
          let buffer = "";
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() || "";

            for (const line of lines) {
              if (line.startsWith("data: ")) {
                const data = line.slice(6);
                if (data === "[DONE]") continue;
                try {
                  const event = JSON.parse(data);
                  if (event.content) {
                    setMessages((prev) => {
                      const updated = [...prev];
                      const last = updated[updated.length - 1];
                      if (last.role === "assistant") {
                        last.content += event.content;
                      }
                      return updated;
                    });
                  }
                } catch {
                  // non-JSON SSE lines are fine to skip
                }
              }
            }
          }
        }
      } catch (error) {
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last.role === "assistant") {
            last.content = `[Connection error] ${error instanceof Error ? error.message : `Please check if AgentOS is running at ${AGENT_OS_URL}`}`;
          }
          return updated;
        });
      } finally {
        setIsStreaming(false);
      }
    },
    [activeTarget, targetName, sessionId],
  );

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex items-center gap-3 border-b border-[var(--border-primary)] bg-[var(--bg-secondary)] px-6 py-3">
        <div className="h-2.5 w-2.5 rounded-full bg-[var(--success)]" />
        <h2 className="text-sm font-semibold">{targetName}</h2>
        <span className="text-xs text-[var(--text-muted)]">Session: {sessionId.slice(0, 8)}</span>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto py-4">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--bg-tertiary)] border border-[var(--border-primary)]">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" strokeWidth="1.5">
                <path d="M12 2a10 10 0 0 1 10 10 10 10 0 0 1-10 10A10 10 0 0 1 2 12 10 10 0 0 1 12 2z" />
                <path d="M12 16v-4M12 8h.01" />
              </svg>
            </div>
            <div>
              <p className="text-sm font-medium text-[var(--text-primary)]">Chat with {targetName}</p>
              <p className="mt-1 text-xs text-[var(--text-muted)]">Describe your ops requirements in natural language</p>
            </div>
            <div className="mt-4 flex flex-wrap justify-center gap-2">
              {[
                "Check cluster health",
                "View Pod anomalies",
                "Query errors in last 1h",
                "Analyze CPU usage trend",
              ].map((q) => (
                <button
                  key={q}
                  onClick={() => handleSend(q)}
                  className="rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] px-3 py-1.5 text-xs text-[var(--text-secondary)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)]"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}
        {isStreaming && (
          <div className="flex items-center gap-2 px-4 py-2">
            <div className="flex gap-1">
              <div className="h-1.5 w-1.5 animate-bounce rounded-full bg-[var(--accent)]" style={{ animationDelay: "0ms" }} />
              <div className="h-1.5 w-1.5 animate-bounce rounded-full bg-[var(--accent)]" style={{ animationDelay: "150ms" }} />
              <div className="h-1.5 w-1.5 animate-bounce rounded-full bg-[var(--accent)]" style={{ animationDelay: "300ms" }} />
            </div>
            <span className="text-xs text-[var(--text-muted)]">Thinking...</span>
          </div>
        )}
      </div>

      {/* Input */}
      <ChatInput onSend={handleSend} disabled={isStreaming} />
    </div>
  );
}
