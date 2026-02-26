"use client";

import { useState, useEffect, useCallback } from "react";

const AGENT_OS_URL = process.env.NEXT_PUBLIC_AGENT_OS_URL || "http://localhost:8000";

interface ClusterStatus {
  name: string;
  status: "healthy" | "warning" | "critical" | "unknown";
  nodes: { total: number; ready: number };
  pods: { total: number; running: number; pending: number; failed: number };
  cpu: { used: number; total: number };
  memory: { used: number; total: number };
}

interface ComponentStatus {
  name: string;
  namespace: string;
  status: "running" | "degraded" | "stopped" | "unknown";
  replicas: string;
}

const MOCK_CLUSTER: ClusterStatus = {
  name: "k8s-prod",
  status: "healthy",
  nodes: { total: 6, ready: 6 },
  pods: { total: 142, running: 138, pending: 2, failed: 2 },
  cpu: { used: 45, total: 100 },
  memory: { used: 62, total: 100 },
};

const MOCK_COMPONENTS: ComponentStatus[] = [
  { name: "ArgoCD", namespace: "argocd", status: "running", replicas: "3/3" },
  { name: "VictoriaMetrics", namespace: "monitoring", status: "running", replicas: "1/1" },
  { name: "VMAgent", namespace: "monitoring", status: "running", replicas: "2/2" },
  { name: "kube-prometheus", namespace: "monitoring", status: "running", replicas: "1/1" },
  { name: "VictoriaLogs", namespace: "logging", status: "running", replicas: "1/1" },
  { name: "Grafana", namespace: "monitoring", status: "running", replicas: "1/1" },
];

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    healthy: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
    running: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
    warning: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    degraded: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    critical: "bg-red-500/10 text-red-400 border-red-500/20",
    stopped: "bg-red-500/10 text-red-400 border-red-500/20",
    unknown: "bg-gray-500/10 text-gray-400 border-gray-500/20",
  };
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-medium ${colors[status] || colors.unknown}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {status}
    </span>
  );
}

function MetricCard({ label, value, total, unit }: { label: string; value: number; total: number; unit: string }) {
  const pct = Math.round((value / total) * 100);
  const color = pct > 80 ? "bg-red-500" : pct > 60 ? "bg-amber-500" : "bg-emerald-500";
  return (
    <div className="rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] p-4">
      <div className="mb-2 text-xs text-[var(--text-muted)]">{label}</div>
      <div className="mb-1 text-2xl font-bold">{pct}<span className="text-sm font-normal text-[var(--text-muted)]">%</span></div>
      <div className="h-1.5 overflow-hidden rounded-full bg-[var(--bg-primary)]">
        <div className={`h-full rounded-full ${color} transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <div className="mt-1 text-[10px] text-[var(--text-muted)]">{value}{unit} / {total}{unit}</div>
    </div>
  );
}

export function ClusterDashboard() {
  const [cluster] = useState<ClusterStatus>(MOCK_CLUSTER);
  const [components] = useState<ComponentStatus[]>(MOCK_COMPONENTS);
  const [lastRefresh, setLastRefresh] = useState(new Date());

  const refresh = useCallback(() => {
    setLastRefresh(new Date());
  }, []);

  return (
    <div className="p-6">
      {/* Header */}
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold">Cluster Dashboard</h2>
          <p className="text-xs text-[var(--text-muted)]">
            Last update: {lastRefresh.toLocaleTimeString("en-US")}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status={cluster.status} />
          <button
            onClick={refresh}
            className="rounded-lg border border-[var(--border-primary)] px-3 py-1.5 text-xs text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-hover)]"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Metrics grid */}
      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] p-4">
          <div className="mb-2 text-xs text-[var(--text-muted)]">Nodes</div>
          <div className="text-2xl font-bold">
            {cluster.nodes.ready}<span className="text-sm font-normal text-[var(--text-muted)]">/{cluster.nodes.total}</span>
          </div>
          <div className="text-[10px] text-emerald-400">All Ready</div>
        </div>
        <div className="rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] p-4">
          <div className="mb-2 text-xs text-[var(--text-muted)]">Pods</div>
          <div className="text-2xl font-bold">{cluster.pods.running}</div>
          <div className="flex gap-2 text-[10px]">
            <span className="text-amber-400">{cluster.pods.pending} Pending</span>
            <span className="text-red-400">{cluster.pods.failed} Failed</span>
          </div>
        </div>
        <MetricCard label="CPU Usage" value={cluster.cpu.used} total={cluster.cpu.total} unit="C" />
        <MetricCard label="Memory Usage" value={cluster.memory.used} total={cluster.memory.total} unit="GB" />
      </div>

      {/* Component status */}
      <div className="rounded-xl border border-[var(--border-primary)] bg-[var(--bg-secondary)]">
        <div className="border-b border-[var(--border-primary)] px-5 py-3">
          <h3 className="text-sm font-semibold">Infrastructure Components</h3>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-[var(--border-primary)] text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              <th className="px-5 py-2.5 text-left font-medium">Component</th>
              <th className="px-5 py-2.5 text-left font-medium">Namespace</th>
              <th className="px-5 py-2.5 text-left font-medium">Status</th>
              <th className="px-5 py-2.5 text-left font-medium">Replicas</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-primary)]">
            {components.map((comp) => (
              <tr key={comp.name} className="text-sm transition-colors hover:bg-[var(--bg-hover)]">
                <td className="px-5 py-3 font-medium">{comp.name}</td>
                <td className="px-5 py-3 font-mono text-xs text-[var(--text-secondary)]">{comp.namespace}</td>
                <td className="px-5 py-3"><StatusBadge status={comp.status} /></td>
                <td className="px-5 py-3 text-xs text-[var(--text-secondary)]">{comp.replicas}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
