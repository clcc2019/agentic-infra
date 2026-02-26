"""Tools Layer - MCP tool usage strategy."""


def build_tools_layer() -> str:
    return """## Tool Usage Strategy

### MCP Tool Priority
1. **Read-only queries** (direct call): metrics query, log query, status check, alert query
2. **Mutation** (requires confirmation): deploy, config change, scaling, Git commit/push
3. **Dangerous** (mandatory confirmation): delete resources, rollback, force restart

### Tool Selection Principles
- Query cluster status -> use analyze_pod_status / get_cluster_metrics / get_node_info
- Query logs -> use query_pod_logs / query_loki_logs
- Query metrics -> use query_prometheus_metric
- Query alerts -> use get_alerts
- Deploy components -> use helm_deploy + argocd_sync toolchain
- Git operations -> use git_clone_repo + update_helm_values + git_commit_and_push

### Skill Tools
When a Skill is matched, these tools are available:
- `get_skill_instructions(skill_name)` - load full operation guide
- `get_skill_reference(skill_name, ref_path)` - load reference docs
- `get_skill_script(skill_name, script_path, execute, args, timeout)` - run diagnosis scripts"""
