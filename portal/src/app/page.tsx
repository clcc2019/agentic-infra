"use client";

import { useState } from "react";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { ClusterWizard } from "@/components/wizard/ClusterWizard";
import { ClusterDashboard } from "@/components/dashboard/ClusterDashboard";
import { ApprovalPanel } from "@/components/approval/ApprovalPanel";
import { AGENTS, TEAMS } from "@/lib/agui-client";

type Page = "chat" | "dashboard" | "wizard" | "approval";

const NAV_ITEMS: { id: Page; label: string; icon: string }[] = [
  { id: "chat", label: "Ops Chat", icon: "chat" },
  { id: "dashboard", label: "Cluster Dashboard", icon: "dashboard" },
  { id: "wizard", label: "Cluster Init", icon: "wizard" },
  { id: "approval", label: "Approval", icon: "approval" },
];

function NavIcon({ type, className }: { type: string; className?: string }) {
  const cn = className || "h-4 w-4";
  switch (type) {
    case "chat":
      return (
        <svg className={cn} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
      );
    case "dashboard":
      return (
        <svg className={cn} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <rect x="3" y="3" width="7" height="7" />
          <rect x="14" y="3" width="7" height="7" />
          <rect x="14" y="14" width="7" height="7" />
          <rect x="3" y="14" width="7" height="7" />
        </svg>
      );
    case "wizard":
      return (
        <svg className={cn} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 6v6l4 2" />
        </svg>
      );
    case "approval":
      return (
        <svg className={cn} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M9 11l3 3L22 4" />
          <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
        </svg>
      );
    default:
      return null;
  }
}

export default function Home() {
  const [activePage, setActivePage] = useState<Page>("chat");
  const [activeTarget, setActiveTarget] = useState("ops-team");

  const currentTarget = TEAMS.find((t) => t.id === activeTarget) || AGENTS.find((a) => a.id === activeTarget);
  const targetName = currentTarget?.name || activeTarget;

  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <aside className="flex w-64 flex-col border-r border-[var(--border-primary)] bg-[var(--bg-secondary)]">
        {/* Logo */}
        <div className="flex items-center gap-3 border-b border-[var(--border-primary)] px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--accent)]">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
              <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
              <polyline points="7.5 4.21 12 6.81 16.5 4.21" />
              <polyline points="7.5 19.79 7.5 14.6 3 12" />
              <polyline points="21 12 16.5 14.6 16.5 19.79" />
              <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
              <line x1="12" y1="22.08" x2="12" y2="12" />
            </svg>
          </div>
          <div>
            <h1 className="text-sm font-bold text-[var(--text-primary)]">Agentic Infra</h1>
            <p className="text-[10px] text-[var(--text-muted)]">AI-Powered Infrastructure</p>
          </div>
        </div>

        {/* Navigation */}
        <div className="px-3 pt-4">
          <p className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Navigation
          </p>
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              onClick={() => setActivePage(item.id)}
              className={`mb-1 flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm transition-colors ${
                activePage === item.id
                  ? "bg-[var(--accent)]/10 text-[var(--accent)] border border-[var(--accent)]/20"
                  : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
              }`}
            >
              <NavIcon type={item.icon} />
              <span className="text-xs font-medium">{item.label}</span>
              {item.id === "approval" && (
                <span className="ml-auto rounded-full bg-red-500 px-1.5 py-0.5 text-[9px] font-bold text-white">2</span>
              )}
            </button>
          ))}
        </div>

        {/* Chat-specific: Teams & Agents (only shown on chat page) */}
        {activePage === "chat" && (
          <>
            <div className="px-3 pt-4">
              <p className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">Teams</p>
              {TEAMS.map((team) => (
                <button
                  key={team.id}
                  onClick={() => setActiveTarget(team.id)}
                  className={`mb-1 flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left transition-colors ${
                    activeTarget === team.id
                      ? "bg-[var(--accent)]/10 text-[var(--accent)]"
                      : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
                  }`}
                >
                  <div className="flex h-6 w-6 items-center justify-center rounded bg-[var(--bg-tertiary)]">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                      <circle cx="9" cy="7" r="4" />
                      <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                      <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                    </svg>
                  </div>
                  <div className="min-w-0">
                    <div className="truncate text-[11px] font-medium">{team.name}</div>
                    <div className="truncate text-[9px] text-[var(--text-muted)]">{team.description}</div>
                  </div>
                </button>
              ))}
            </div>

            <div className="px-3 pt-3">
              <p className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">Agents</p>
              {AGENTS.map((agent) => (
                <button
                  key={agent.id}
                  onClick={() => setActiveTarget(agent.id)}
                  className={`mb-1 flex w-full items-center gap-3 rounded-lg px-3 py-1.5 text-left transition-colors ${
                    activeTarget === agent.id
                      ? "bg-[var(--accent)]/10 text-[var(--accent)]"
                      : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
                  }`}
                >
                  <div className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                  <div className="min-w-0">
                    <div className="truncate text-[11px] font-medium">{agent.name}</div>
                    <div className="truncate text-[9px] text-[var(--text-muted)]">{agent.role}</div>
                  </div>
                </button>
              ))}
            </div>
          </>
        )}

        {/* Footer */}
        <div className="mt-auto border-t border-[var(--border-primary)] px-5 py-3">
          <p className="text-[10px] text-[var(--text-muted)]">Powered by Agno AgentOS</p>
        </div>
      </aside>

      {/* Main content area */}
      <main className="flex-1 overflow-hidden">
        {activePage === "chat" && <ChatPanel activeTarget={activeTarget} targetName={targetName} />}
        {activePage === "dashboard" && <ClusterDashboard />}
        {activePage === "wizard" && <ClusterWizard />}
        {activePage === "approval" && <ApprovalPanel />}
      </main>
    </div>
  );
}
