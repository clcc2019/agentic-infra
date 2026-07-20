"use client";

import { useState, useCallback, useEffect, useMemo } from "react";
import { streamRun } from "@/lib/runtime-client";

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

type DeploymentPhase = "idle" | "planning" | "planned" | "applying" | "completed" | "plan-error" | "apply-error";

export function ClusterWizard() {
  const [currentStep, setCurrentStep] = useState(0);
  const [phase, setPhase] = useState<DeploymentPhase>("idle");
  const [planOutput, setPlanOutput] = useState("");
  const [applyOutput, setApplyOutput] = useState("");
  const [runError, setRunError] = useState("");
  const [planSessionId, setPlanSessionId] = useState<string>();
  const [plannedScope, setPlannedScope] = useState<string>();
  const [approved, setApproved] = useState(false);

  const [clusterConfig, setClusterConfig] = useState<ClusterConfig>({
    name: "",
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

  const deploymentScope = useMemo(() => {
    const selectedComponents = Object.entries(components)
      .filter(([, v]) => v)
      .map(([k]) => k);

    return [
      `Cluster name: ${clusterConfig.name.trim()}`,
      `Kubernetes context: ${clusterConfig.context.trim() || "resolve current-context during planning and state it explicitly"}`,
      `Components: ${selectedComponents.join(", ")}`,
      `Sizing profile: ${sizing.profile}`,
      `StorageClass: ${sizing.storageClass.trim() || "cluster default"}`,
    ].join("\n");
  }, [clusterConfig, components, sizing]);

  const planIsCurrent = Boolean(planSessionId && plannedScope === deploymentScope);
  const busy = phase === "planning" || phase === "applying";

  useEffect(() => {
    if (plannedScope && plannedScope !== deploymentScope) {
      setPlanSessionId(undefined);
      setPlannedScope(undefined);
      setApproved(false);
      setPhase("idle");
      setRunError("The configuration changed, so the previous plan and approval were invalidated.");
    }
  }, [deploymentScope, plannedScope]);

  const handlePlan = useCallback(async () => {
    const scopeSnapshot = deploymentScope;
    setPhase("planning");
    setPlanOutput("");
    setApplyOutput("");
    setRunError("");
    setPlanSessionId(undefined);
    setPlannedScope(undefined);
    setApproved(false);

    const planRequest = `Prepare a read-only cluster initialization deployment plan for this exact scope:
${scopeSnapshot}

Use the infra-deploy-guide skill. Do not install, apply, sync, push, restart, or change any resource.
Inspect the target first and return:
1. the exact Kubernetes context and namespaces;
2. prerequisite and reachability evidence;
3. Helm template/diff, kubectl diff, or Argo CD diff evidence as applicable;
4. ordered execution commands scoped to the explicit context and namespaces;
5. verification steps and a concrete rollback path.
Stop after presenting the plan for human review.`;

    let content = "";
    try {
      const result = await streamRun(
        { message: planRequest, stream: true, mode: "plan", approved: false },
        (event) => {
          if (event.content) {
            content += event.content;
            setPlanOutput(content);
          }
        },
      );
      if (!result.sessionId) throw new Error("Planning completed without a resumable Codex session ID");
      if (!content.trim()) throw new Error("Planning completed without a reviewable plan");
      setPlanSessionId(result.sessionId);
      setPlannedScope(scopeSnapshot);
      setPhase("planned");
    } catch (error) {
      setRunError(error instanceof Error ? error.message : "Unable to generate deployment plan");
      setPhase("plan-error");
    }
  }, [deploymentScope]);

  const handleApply = useCallback(async () => {
    if (!approved || !planSessionId || !plannedScope || plannedScope !== deploymentScope) {
      setRunError("The deployment scope changed or the reviewed plan is no longer valid. Generate a new plan.");
      return;
    }

    const approvedScope = plannedScope;
    setPhase("applying");
    setApplyOutput("");
    setRunError("");
    setApproved(false);

    const applyRequest = `The user reviewed and explicitly approved the deployment plan from the previous turn.
Execute only that plan for this unchanged scope:
${approvedScope}

Use the infra-deploy-guide skill. Reconfirm the exact context and rollback path before the first mutation,
execute only the reviewed commands, stop on ambiguity or unexpected drift, and return verification evidence.`;

    let content = "";
    try {
      await streamRun(
        {
          message: applyRequest,
          session_id: planSessionId,
          stream: true,
          mode: "apply",
          approved: true,
        },
        (event) => {
          if (event.content) {
            content += event.content;
            setApplyOutput(content);
          }
        },
      );
      setPhase("completed");
    } catch (error) {
      setRunError(error instanceof Error ? error.message : "Deployment failed");
      setPlanSessionId(undefined);
      setPlannedScope(undefined);
      setPhase("apply-error");
    }
  }, [approved, deploymentScope, planSessionId, plannedScope]);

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
              <label className="mb-1 block text-xs font-medium text-[var(--text-secondary)]">Context (optional)</label>
              <input
                type="text"
                value={clusterConfig.context}
                onChange={(e) => setClusterConfig({ ...clusterConfig, context: e.target.value })}
                placeholder="Uses current-context by default"
                className="w-full rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] px-3 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--accent)]"
              />
              <p className="mt-1 text-[10px] text-[var(--text-muted)]">
                The runtime uses its configured KUBECONFIG; credentials are never sent through chat.
              </p>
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
                  <tr><td className="py-1.5 text-[var(--text-muted)]">Context</td><td>{clusterConfig.context || "resolve during planning"}</td></tr>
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

            {runError && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-400">
                {runError}
              </div>
            )}

            {(phase === "planning" || planOutput) && (
              <div>
                <div className="mb-2 flex items-center justify-between">
                  <div className="text-xs font-medium">Read-only Plan & Rollback</div>
                  {planSessionId && <div className="font-mono text-[10px] text-[var(--text-muted)]">Session {planSessionId.slice(0, 8)}</div>}
                </div>
                <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-lg bg-[var(--bg-primary)] p-4 font-mono text-xs leading-relaxed text-[var(--text-secondary)]">
                  {planOutput || "Codex is inspecting the target and preparing the plan..."}
                </pre>
              </div>
            )}

            {(phase === "applying" || applyOutput) && (
              <div>
                <div className="mb-2 text-xs font-medium">Apply & Verification</div>
                <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-lg bg-[var(--bg-primary)] p-4 font-mono text-xs leading-relaxed text-[var(--text-secondary)]">
                  {applyOutput || "Codex is applying the reviewed plan..."}
                </pre>
              </div>
            )}

            {phase === "completed" && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">
                The reviewed deployment plan completed. Verify the evidence above before closing the change.
              </div>
            )}

            {phase !== "completed" && (
              <button
                onClick={() => void handlePlan()}
                disabled={busy}
                className="w-full rounded-lg border border-[var(--accent)] py-3 text-sm font-semibold text-[var(--accent)] transition-colors hover:bg-[var(--accent)]/10 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {phase === "planning"
                  ? "Generating Read-only Plan..."
                  : phase === "applying"
                    ? "Applying Reviewed Plan..."
                    : planIsCurrent
                      ? "Regenerate Plan"
                      : "Generate Read-only Plan"}
              </button>
            )}

            {planIsCurrent && phase === "planned" && (
              <div className="space-y-3 rounded-lg border border-[var(--border-primary)] p-4">
                <label className="flex cursor-pointer items-start gap-3 text-xs leading-relaxed text-[var(--text-secondary)]">
                  <input
                    type="checkbox"
                    checked={approved}
                    onChange={(event) => setApproved(event.target.checked)}
                    className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--accent)]"
                  />
                  <span>
                    I reviewed the plan, diff evidence, target context, and rollback path above. I explicitly approve
                    applying only this unchanged scope.
                  </span>
                </label>
                <button
                  onClick={() => void handleApply()}
                  disabled={!approved}
                  className="w-full rounded-lg bg-red-500 py-3 text-sm font-semibold text-white transition-colors hover:bg-red-400 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Apply Reviewed Plan
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Navigation */}
      <div className="mt-6 flex justify-between">
        <button
          onClick={() => setCurrentStep((s) => Math.max(0, s - 1))}
          disabled={currentStep === 0 || busy}
          className="rounded-lg border border-[var(--border-primary)] px-6 py-2 text-sm text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-hover)] disabled:opacity-40"
        >
          Previous
        </button>
        {currentStep < STEPS.length - 1 && (
          <button
            onClick={() => setCurrentStep((s) => Math.min(STEPS.length - 1, s + 1))}
            disabled={!canNext || busy}
            className="rounded-lg bg-[var(--accent)] px-6 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-40"
          >
            Next
          </button>
        )}
      </div>
    </div>
  );
}
