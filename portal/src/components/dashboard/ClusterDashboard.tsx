"use client";

import { useCallback, useEffect, useState } from "react";

interface RuntimeStatus {
  status: "ok" | "degraded";
  codex_available: boolean;
  skills: number;
}

interface SkillInfo {
  name: string;
  description: string;
  has_scripts: boolean;
  has_references: boolean;
}

interface SkillsStatus {
  total: number;
  skills: SkillInfo[];
}

export function ClusterDashboard() {
  const [runtime, setRuntime] = useState<RuntimeStatus>();
  const [skills, setSkills] = useState<SkillsStatus>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [runtimeResponse, skillsResponse] = await Promise.all([
        fetch("/api/status", { cache: "no-store" }),
        fetch("/api/skills/status", { cache: "no-store" }),
      ]);
      if (!runtimeResponse.ok || !skillsResponse.ok) {
        throw new Error(`Runtime returned ${runtimeResponse.status}/${skillsResponse.status}`);
      }
      setRuntime(await runtimeResponse.json());
      setSkills(await skillsResponse.json());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load runtime status");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold">Codex Runtime & Skills</h2>
          <p className="text-xs text-[var(--text-muted)]">The runtime discovers skills; Codex invokes native CLIs directly.</p>
        </div>
        <button
          onClick={() => void refresh()}
          disabled={loading}
          className="rounded-lg border border-[var(--border-primary)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-50"
        >
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {error && <div className="mb-5 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-400">{error}</div>}

      <div className="mb-6 grid grid-cols-3 gap-4">
        <StatusCard label="Runtime" value={runtime?.status || "unknown"} healthy={runtime?.status === "ok"} />
        <StatusCard label="Codex CLI" value={runtime?.codex_available ? "available" : "missing"} healthy={runtime?.codex_available === true} />
        <StatusCard label="Skills" value={String(runtime?.skills ?? 0)} healthy={(runtime?.skills ?? 0) > 0} />
      </div>

      <div className="rounded-xl border border-[var(--border-primary)] bg-[var(--bg-secondary)]">
        <div className="border-b border-[var(--border-primary)] px-5 py-3">
          <h3 className="text-sm font-semibold">Discovered Skills</h3>
        </div>
        <div className="divide-y divide-[var(--border-primary)]">
          {skills?.skills.map((skill) => (
            <div key={skill.name} className="flex items-start justify-between gap-6 px-5 py-4">
              <div>
                <div className="font-mono text-sm font-medium text-[var(--accent)]">${skill.name}</div>
                <p className="mt-1 max-w-3xl text-xs leading-relaxed text-[var(--text-muted)]">{skill.description}</p>
              </div>
              <div className="flex shrink-0 gap-2 text-[10px]">
                {skill.has_scripts && <span className="rounded bg-blue-500/10 px-2 py-1 text-blue-400">scripts</span>}
                {skill.has_references && <span className="rounded bg-purple-500/10 px-2 py-1 text-purple-400">references</span>}
              </div>
            </div>
          ))}
          {!loading && !skills?.skills.length && <div className="px-5 py-8 text-center text-xs text-[var(--text-muted)]">No skills discovered.</div>}
        </div>
      </div>
    </div>
  );
}

function StatusCard({ label, value, healthy }: { label: string; value: string; healthy: boolean }) {
  return (
    <div className="rounded-xl border border-[var(--border-primary)] bg-[var(--bg-secondary)] p-4">
      <div className="text-xs text-[var(--text-muted)]">{label}</div>
      <div className="mt-2 flex items-center gap-2">
        <span className={`h-2 w-2 rounded-full ${healthy ? "bg-emerald-400" : "bg-amber-400"}`} />
        <span className="text-lg font-semibold capitalize">{value}</span>
      </div>
    </div>
  );
}
