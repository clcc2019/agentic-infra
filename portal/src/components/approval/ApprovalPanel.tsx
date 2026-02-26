"use client";

import { useState, useEffect, useCallback } from "react";

const AGENT_OS_URL = process.env.NEXT_PUBLIC_AGENT_OS_URL || "http://localhost:8000";

interface ApprovalRequest {
  id: string;
  type: "deployment" | "scale" | "config" | "rollback";
  title: string;
  description: string;
  agent: string;
  status: "pending" | "approved" | "rejected";
  created_at: string;
  details: Record<string, string>;
}

const MOCK_APPROVALS: ApprovalRequest[] = [
  {
    id: "apr-001",
    type: "deployment",
    title: "Deploy VictoriaMetrics Stack",
    description: "Deploy victoria-metrics-k8s-stack v0.25.0 in monitoring namespace",
    agent: "InfraDeployAgent",
    status: "pending",
    created_at: new Date().toISOString(),
    details: {
      Chart: "victoria-metrics-k8s-stack",
      Version: "0.25.0",
      Namespace: "monitoring",
      Profile: "medium (4C/8G)",
    },
  },
  {
    id: "apr-002",
    type: "scale",
    title: "Scale Redis Replicas",
    description: "Scale redis-cluster replicas from 3 to 5",
    agent: "MiddlewareAgent",
    status: "pending",
    created_at: new Date(Date.now() - 600000).toISOString(),
    details: {
      Resource: "StatefulSet/redis-cluster",
      Namespace: "middleware",
      "Current Replicas": "3",
      "Target Replicas": "5",
    },
  },
];

function TypeBadge({ type }: { type: string }) {
  const styles: Record<string, string> = {
    deployment: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    scale: "bg-purple-500/10 text-purple-400 border-purple-500/20",
    config: "bg-cyan-500/10 text-cyan-400 border-cyan-500/20",
    rollback: "bg-orange-500/10 text-orange-400 border-orange-500/20",
  };
  return (
    <span className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${styles[type] || styles.config}`}>
      {type}
    </span>
  );
}

export function ApprovalPanel() {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>(MOCK_APPROVALS);
  const [filter, setFilter] = useState<"all" | "pending" | "approved" | "rejected">("all");

  const handleApprove = useCallback((id: string) => {
    setApprovals((prev) => prev.map((a) => (a.id === id ? { ...a, status: "approved" } : a)));
  }, []);

  const handleReject = useCallback((id: string) => {
    setApprovals((prev) => prev.map((a) => (a.id === id ? { ...a, status: "rejected" } : a)));
  }, []);

  const filtered = filter === "all" ? approvals : approvals.filter((a) => a.status === filter);
  const pendingCount = approvals.filter((a) => a.status === "pending").length;

  return (
    <div className="p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold">Approval Management</h2>
          <p className="text-xs text-[var(--text-muted)]">{pendingCount} pending approval request(s)</p>
        </div>
        <div className="flex gap-1 rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] p-1">
          {(["all", "pending", "approved", "rejected"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`rounded-md px-3 py-1 text-xs transition-colors ${
                filter === f ? "bg-[var(--accent)] text-white" : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              }`}
            >
              {f === "all" ? "All" : f === "pending" ? "Pending" : f === "approved" ? "Approved" : "Rejected"}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        {filtered.map((approval) => (
          <div
            key={approval.id}
            className="rounded-xl border border-[var(--border-primary)] bg-[var(--bg-secondary)] p-5"
          >
            <div className="mb-3 flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h4 className="text-sm font-semibold">{approval.title}</h4>
                  <TypeBadge type={approval.type} />
                </div>
                <p className="mt-1 text-xs text-[var(--text-muted)]">{approval.description}</p>
              </div>
              <div className="text-right text-[10px] text-[var(--text-muted)]">
                <div>{approval.agent}</div>
                <div>{new Date(approval.created_at).toLocaleString("en-US")}</div>
              </div>
            </div>

            <div className="mb-4 rounded-lg bg-[var(--bg-tertiary)] p-3">
              <table className="w-full text-xs">
                <tbody>
                  {Object.entries(approval.details).map(([k, v]) => (
                    <tr key={k}>
                      <td className="py-1 pr-4 text-[var(--text-muted)]">{k}</td>
                      <td className="py-1 font-mono">{v}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {approval.status === "pending" ? (
              <div className="flex gap-3">
                <button
                  onClick={() => handleApprove(approval.id)}
                  className="flex-1 rounded-lg bg-emerald-600 py-2 text-sm font-medium text-white transition-colors hover:bg-emerald-500"
                >
                  Approve
                </button>
                <button
                  onClick={() => handleReject(approval.id)}
                  className="flex-1 rounded-lg border border-red-500/30 py-2 text-sm font-medium text-red-400 transition-colors hover:bg-red-500/10"
                >
                  Reject
                </button>
              </div>
            ) : (
              <div className={`text-center text-xs font-medium ${approval.status === "approved" ? "text-emerald-400" : "text-red-400"}`}>
                {approval.status === "approved" ? "Approved" : "Rejected"}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
