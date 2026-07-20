# Agentic Infra operating rules

This repository uses Codex CLI as its only agent runtime. Domain behavior lives in `skills/*/SKILL.md`; actual operations use native CLIs and bundled skill scripts.

## Workflow

1. State the active Kubernetes context, namespace, host, or Git repository before acting.
2. Match and read the relevant `skills/<name>/SKILL.md` completely.
3. Start with read-only inspection and preserve concise command evidence.
4. Prefer `kubectl`, `helm`, `argocd`, `git`, `ssh`, `curl`, and skill scripts. Do not introduce Agno or new MCP dependencies.
5. Show a diff or execution plan and rollback path before a mutation.
6. Require explicit scope approval before install, apply, sync, push, scale, restart, rollback, restore, delete, or other external writes.
7. Never print kubeconfig contents, tokens, passwords, Secret values, or authorization headers.

## Verification

- Python: `uv run ruff check .` and `uv run pytest`
- Portal: `npm run typecheck` and `npm run build` from `portal/`
- Skills: validate each directory with the skill validator when it is available.
