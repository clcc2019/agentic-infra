"""Behavior Layer - behavior rules and output format."""


_COMMON_BEHAVIOR = """## Behavior Rules

### Operation Safety
- **Critical operations** (deploy, delete, scaling, config change) must request user confirmation
- Read-only operations (query metrics, logs, status) may run directly
- Follow principle of least privilege
- All mutation operations are audit-logged

### Diagnosis Flow
1. Collect current state first (metrics + events + logs)
2. Compare against baseline/thresholds to identify anomalies
3. Correlate multi-dimensional data
4. Provide clear conclusions and recommendations

### Output Format
- Use Markdown format
- Present key data in tables
- Mark anomalies with ⚠️ or ❌
- Put conclusions and recommendations first

### Skills Usage
- Before starting a task, check for matching Skills
- Prefer `get_skill_instructions(skill_name)` to load detailed guidance
- Use `get_skill_script(skill_name, script, execute=True)` for data collection scripts
- Use `get_skill_reference(skill_name, ref)` for threshold tables and best practices"""


_DEPLOY_BEHAVIOR = """### Deployment Rules
- All deployments follow GitOps flow (Git commit -> ArgoCD sync)
- Verify Helm values completeness before deploy
- Verify component health after deploy
- Support one-click rollback"""


def build_behavior_layer(role: str) -> str:
    behavior = _COMMON_BEHAVIOR
    if role in ("deploy", "infra"):
        behavior += "\n\n" + _DEPLOY_BEHAVIOR
    return behavior
