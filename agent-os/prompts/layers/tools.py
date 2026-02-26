"""Tools Layer — MCP 工具使用策略。"""


def build_tools_layer() -> str:
    return """## 工具使用策略

### MCP 工具优先级
1. **只读查询类**（直接调用）：指标查询、日志查询、状态检查、告警查询
2. **变更类**（需确认）：部署、配置变更、扩缩容、Git 提交推送
3. **危险类**（强制确认）：删除资源、回滚版本、强制重启

### 工具选择原则
- 查询集群状态 → 使用 analyze_pod_status / get_cluster_metrics / get_node_info
- 查询日志 → 使用 query_pod_logs / query_loki_logs
- 查询指标 → 使用 query_prometheus_metric
- 查询告警 → 使用 get_alerts
- 部署组件 → 使用 helm_deploy + argocd_sync 工具链
- Git 操作 → 使用 git_clone_repo + update_helm_values + git_commit_and_push

### Skill 工具
当匹配到 Skill 时，以下工具可用：
- `get_skill_instructions(skill_name)` — 加载完整操作指南
- `get_skill_reference(skill_name, ref_path)` — 加载参考文档
- `get_skill_script(skill_name, script_path, execute, args, timeout)` — 执行诊断脚本"""
