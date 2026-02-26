"use client";

import { useState, useCallback } from "react";

interface WizardStep {
  id: string;
  title: string;
  description: string;
}

const STEPS: WizardStep[] = [
  { id: "cluster", title: "Cluster Connection", description: "Configure target Kubernetes cluster" },
  { id: "components", title: "Component Selection", description: "Select infrastructure components to deploy" },
  { id: "config", title: "Configuration", description: "Configure component parameters and resource sizing" },
  { id: "review", title: "Review & Deploy", description: "Preview and confirm deployment plan" },
];

interface ClusterConfig {
  name: string;
  kubeconfig: string;
  context: string;
}

interface ComponentSelection {
  argocd: boolean;
  victoriaMetrics: boolean;
  kubePrometheus: boolean;
  victoriaLogs: boolean;
}

interface SizingProfile {
  profile: "small" | "medium" | "large";
  storageClass: string;
}

const AGENT_OS_URL = process.env.NEXT_PUBLIC_AGENT_OS_URL || "http://localhost:8000";

export function ClusterWizard() {
  const [currentStep, setCurrentStep] = useState(0);
  const [deploying, setDeploying] = useState(false);
  const [deployLog, setDeployLog] = useState<string[]>([]);

  const [clusterConfig, setClusterConfig] = useState<ClusterConfig>({
    name: "",
    kubeconfig: "",
    context: "",
  });

  const [components, setComponents] = useState<ComponentSelection>({
    argocd: true,
    victoriaMetrics: true,
    kubePrometheus: true,
    victoriaLogs: true,
  });

  const [sizing, setSizing] = useState<SizingProfile>({
    profile: "medium",
    storageClass: "",
  });

  const handleDeploy = useCallback(async () => {
    setDeploying(true);
    setDeployLog(["Connecting to AgentOS..."]);

    const selectedComponents = Object.entries(components)
      .filter(([, v]) => v)
      .map(([k]) => k);

    const deployRequest = `Please execute cluster initialization deployment:
Cluster name: ${clusterConfig.name}
Cluster context: ${clusterConfig.context || "default"}
Components to deploy: ${selectedComponents.join(", ")}
Sizing profile: ${sizing.profile}
StorageClass: ${sizing.storageClass || "default"}

Please deploy all selected components following the ClusterBootstrap workflow.`;

    try {
      const response = await fetch(`${AGENT_OS_URL}/workflows/ClusterBootstrap/runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: deployRequest, stream: true }),
      });

      if (!response.ok) throw new Error(`Deployment request failed: ${response.status}`);

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const text = decoder.decode(value, { stream: true });
          const lines = text.split("\n").filter((l) => l.startsWith("data: "));
          for (const line of lines) {
            const data = line.slice(6);
            if (data === "[DONE]") continue;
            try {
              const event = JSON.parse(data);
              if (event.content) {
                setDeployLog((prev) => [...prev, event.content]);
              }
            } catch {
              // skip non-JSON
            }
          }
        }
      }
      setDeployLog((prev) => [...prev, "--- Deployment completed ---"]);
    } catch (error) {
      setDeployLog((prev) => [
        ...prev,
        `[Error] ${error instanceof Error ? error.message : "Deployment failed"}`,
      ]);
    } finally {
      setDeploying(false);
    }
  }, [clusterConfig, components, sizing]);

  const canNext =
    currentStep === 0
      ? clusterConfig.name.length > 0
      : currentStep === 1
        ? Object.values(components).some(Boolean)
        : true;

  return (
    <div className="mx-auto max-w-3xl px-6 py-8">
      {/* Steps indicator */}
      <div className="mb-8 flex items-center justify-between">
        {STEPS.map((step, idx) => (
          <div key={step.id} className="flex items-center">
            <div className="flex flex-col items-center">
              <div
                className={`flex h-9 w-9 items-center justify-center rounded-full text-sm font-semibold transition-colors ${
                  idx < currentStep
                    ? "bg-[var(--success)] text-white"
                    : idx === currentStep
                      ? "bg-[var(--accent)] text-white"
                      : "bg-[var(--bg-tertiary)] text-[var(--text-muted)] border border-[var(--border-primary)]"
                }`}
              >
                {idx < currentStep ? (
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                ) : (
                  idx + 1
                )}
              </div>
              <span className="mt-2 text-[10px] text-[var(--text-muted)]">{step.title}</span>
            </div>
            {idx < STEPS.length - 1 && (
              <div
                className={`mx-3 h-px w-16 ${
                  idx < currentStep ? "bg-[var(--success)]" : "bg-[var(--border-primary)]"
                }`}
              />
            )}
          </div>
        ))}
      </div>

      {/* Step content */}
      <div className="rounded-xl border border-[var(--border-primary)] bg-[var(--bg-secondary)] p-6">
        <h3 className="mb-1 text-lg font-semibold">{STEPS[currentStep].title}</h3>
        <p className="mb-6 text-sm text-[var(--text-muted)]">{STEPS[currentStep].description}</p>

        {/* Step 0: Cluster connection */}
        {currentStep === 0 && (
          <div className="space-y-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-[var(--text-secondary)]">Cluster Name</label>
              <input
                type="text"
                value={clusterConfig.name}
                onChange={(e) => setClusterConfig({ ...clusterConfig, name: e.target.value })}
                placeholder="e.g. k8s-prod"
                className="w-full rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] px-3 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--accent)]"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-[var(--text-secondary)]">Kubeconfig Content</label>
              <textarea
                value={clusterConfig.kubeconfig}
                onChange={(e) => setClusterConfig({ ...clusterConfig, kubeconfig: e.target.value })}
                placeholder="Paste kubeconfig YAML content..."
                rows={6}
                className="w-full resize-none rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] px-3 py-2.5 font-mono text-xs text-[var(--text-primary)] outline-none focus:border-[var(--accent)]"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-[var(--text-secondary)]">Context (optional)</label>
              <input
                type="text"
                value={clusterConfig.context}
                onChange={(e) => setClusterConfig({ ...clusterConfig, context: e.target.value })}
                placeholder="Uses current-context by default"
                className="w-full rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] px-3 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--accent)]"
              />
            </div>
          </div>
        )}

        {/* Step 1: Component selection */}
        {currentStep === 1 && (
          <div className="space-y-3">
            {[
              { key: "argocd" as const, name: "ArgoCD", desc: "GitOps continuous delivery engine" },
              { key: "victoriaMetrics" as const, name: "VictoriaMetrics Stack", desc: "Metrics storage + VMAgent + VMAlert + Grafana" },
              { key: "kubePrometheus" as const, name: "kube-prometheus-stack", desc: "Metrics collection (node-exporter + kube-state-metrics)" },
              { key: "victoriaLogs" as const, name: "VictoriaLogs", desc: "Log storage + collectors" },
            ].map((comp) => (
              <label
                key={comp.key}
                className={`flex cursor-pointer items-center gap-4 rounded-lg border p-4 transition-colors ${
                  components[comp.key]
                    ? "border-[var(--accent)] bg-[var(--accent)]/5"
                    : "border-[var(--border-primary)] hover:border-[var(--text-muted)]"
                }`}
              >
                <input
                  type="checkbox"
                  checked={components[comp.key]}
                  onChange={(e) => setComponents({ ...components, [comp.key]: e.target.checked })}
                  className="h-4 w-4 rounded accent-[var(--accent)]"
                />
                <div>
                  <div className="text-sm font-medium">{comp.name}</div>
                  <div className="text-xs text-[var(--text-muted)]">{comp.desc}</div>
                </div>
              </label>
            ))}
          </div>
        )}

        {/* Step 2: Configuration */}
        {currentStep === 2 && (
          <div className="space-y-4">
            <div>
              <label className="mb-2 block text-xs font-medium text-[var(--text-secondary)]">Resource Sizing</label>
              <div className="grid grid-cols-3 gap-3">
                {(["small", "medium", "large"] as const).map((p) => (
                  <button
                    key={p}
                    onClick={() => setSizing({ ...sizing, profile: p })}
                    className={`rounded-lg border p-3 text-left transition-colors ${
                      sizing.profile === p
                        ? "border-[var(--accent)] bg-[var(--accent)]/5"
                        : "border-[var(--border-primary)] hover:border-[var(--text-muted)]"
                    }`}
                  >
                    <div className="text-sm font-medium capitalize">{p}</div>
                    <div className="text-[10px] text-[var(--text-muted)]">
                      {p === "small" && "2C/4G per component"}
                      {p === "medium" && "4C/8G per component"}
                      {p === "large" && "8C/16G per component"}
                    </div>
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-[var(--text-secondary)]">StorageClass</label>
              <input
                type="text"
                value={sizing.storageClass}
                onChange={(e) => setSizing({ ...sizing, storageClass: e.target.value })}
                placeholder="e.g. ceph-rbd (leave empty for default)"
                className="w-full rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] px-3 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--accent)]"
              />
            </div>
          </div>
        )}

        {/* Step 3: Review & Deploy */}
        {currentStep === 3 && (
          <div className="space-y-4">
            <div className="rounded-lg bg-[var(--bg-tertiary)] p-4 text-sm">
              <div className="mb-3 font-medium">Deployment Plan</div>
              <table className="w-full text-xs">
                <tbody className="divide-y divide-[var(--border-primary)]">
                  <tr><td className="py-1.5 text-[var(--text-muted)]">Cluster</td><td>{clusterConfig.name || "-"}</td></tr>
                  <tr><td className="py-1.5 text-[var(--text-muted)]">Profile</td><td className="capitalize">{sizing.profile}</td></tr>
                  <tr><td className="py-1.5 text-[var(--text-muted)]">StorageClass</td><td>{sizing.storageClass || "default"}</td></tr>
                  <tr>
                    <td className="py-1.5 text-[var(--text-muted)]">Components</td>
                    <td>
                      {Object.entries(components).filter(([, v]) => v).map(([k]) => (
                        <span key={k} className="mr-2 inline-block rounded bg-[var(--accent)]/10 px-2 py-0.5 text-[10px] text-[var(--accent)]">
                          {k}
                        </span>
                      ))}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {deployLog.length > 0 && (
              <div className="max-h-60 overflow-y-auto rounded-lg bg-[var(--bg-primary)] p-4 font-mono text-xs text-[var(--text-secondary)]">
                {deployLog.map((line, i) => (
                  <div key={i} className="py-0.5">{line}</div>
                ))}
              </div>
            )}

            {!deploying && deployLog.length === 0 && (
              <button
                onClick={handleDeploy}
                className="w-full rounded-lg bg-[var(--accent)] py-3 text-sm font-semibold text-white transition-colors hover:bg-[var(--accent-hover)]"
              >
                Start Deployment
              </button>
            )}
          </div>
        )}
      </div>

      {/* Navigation */}
      <div className="mt-6 flex justify-between">
        <button
          onClick={() => setCurrentStep((s) => Math.max(0, s - 1))}
          disabled={currentStep === 0}
          className="rounded-lg border border-[var(--border-primary)] px-6 py-2 text-sm text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-hover)] disabled:opacity-40"
        >
          Previous
        </button>
        {currentStep < STEPS.length - 1 && (
          <button
            onClick={() => setCurrentStep((s) => Math.min(STEPS.length - 1, s + 1))}
            disabled={!canNext}
            className="rounded-lg bg-[var(--accent)] px-6 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-40"
          >
            Next
          </button>
        )}
      </div>
    </div>
  );
}
