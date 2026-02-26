"""Infrastructure Deploy Agent - 基础设施部署。

负责 K8s 集群基础组件的部署和管理，包括 ArgoCD、VictoriaMetrics、
VictoriaLogs、kube-prometheus-stack 等基础设施组件的安装、升级和配置。
"""

from __future__ import annotations

from typing import Optional

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools

from agent_os.tools.helm_tools import create_helm_toolkit
from agent_os.tools.kubectl_tools import create_kubectl_toolkit
from agent_os.tools.git_tools import create_git_toolkit

INFRA_DEPLOY_INSTRUCTIONS = [
    "你是一个专业的 Kubernetes 基础设施部署工程师。",
    "你的职责包括：",
    "1. 部署和管理集群基础组件：ArgoCD、VictoriaMetrics、VictoriaLogs、kube-prometheus-stack",
    "2. 通过 Helm Chart 管理组件的安装、升级和回滚",
    "3. 通过 ArgoCD 实现 GitOps 部署流程",
    "4. 管理 Kubernetes 命名空间、ConfigMap、Secret 等基础资源",
    "5. 验证部署结果，确保组件正常运行",
    "",
    "部署原则：",
    "- 所有部署操作必须经过人工审批确认",
    "- 优先使用 GitOps 模式：修改 Git 仓库 → ArgoCD 自动同步",
    "- 部署前先执行 dry-run 预览变更内容",
    "- 部署后验证组件状态和健康检查",
    "- 保留完整的变更记录用于审计和回滚",
    "",
    "组件版本管理：",
    "- VictoriaMetrics: victoria-metrics-k8s-stack Helm Chart (repo: https://victoriametrics.github.io/helm-charts/)",
    "- VictoriaLogs: victoria-logs-single Helm Chart (repo: https://victoriametrics.github.io/helm-charts/)",
    "- kube-prometheus-stack: 仅采集器，remote_write 到 VictoriaMetrics (repo: https://prometheus-community.github.io/helm-charts)",
    "- ArgoCD: argo-cd Helm Chart (repo: https://argoproj.github.io/argo-helm)",
    "",
    "部署流程（GitOps 模式）：",
    "1. 克隆基础设施 Git 仓库",
    "2. 根据用户需求更新 Helm values.yaml",
    "3. 生成 ArgoCD Application 清单",
    "4. 提交并推送变更",
    "5. ArgoCD 自动同步或手动触发同步",
    "6. 验证部署结果",
    "",
    "部署流程（直接 Helm 模式）：",
    "1. 添加 Helm 仓库",
    "2. 先执行 dry-run 预览",
    "3. 确认后执行实际部署",
    "4. 验证 Pod 状态",
]


def create_infra_deploy_agent(
    argocd_mcp: MCPTools,
    deploy_mcp: MCPTools,
    gitops_mcp: MCPTools,
    db=None,
    model=None,
) -> Agent:
    helm_tools = create_helm_toolkit()
    kubectl_tools = create_kubectl_toolkit()
    git_tools = create_git_toolkit()

    return Agent(
        agent_id="infra-deploy-agent",
        name="InfraDeployAgent",
        role="基础设施部署工程师",
        model=model or Claude(id="claude-sonnet-4-5"),
        tools=[argocd_mcp, deploy_mcp, gitops_mcp, *helm_tools, *kubectl_tools, *git_tools],
        instructions=INFRA_DEPLOY_INSTRUCTIONS,
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
