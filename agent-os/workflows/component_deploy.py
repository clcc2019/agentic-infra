"""组件部署工作流 - Component Deploy Workflow。

通用的 GitOps 组件部署流程：
1. 克隆/更新 Git 仓库
2. 更新 Helm Values
3. 提交并推送变更
4. 创建/同步 ArgoCD Application
5. 验证部署结果
"""

from __future__ import annotations

from agno.agent import Agent
from agno.workflow import Step, StepOutput, Workflow


def _build_prepare_repo_fn(infra_deploy_agent: Agent):
    """构建仓库准备步骤。"""

    async def prepare_repo(step_input) -> StepOutput:
        user_input = step_input.input or ""
        response = await infra_deploy_agent.arun(
            f"用户部署需求: {user_input}\n\n"
            "请执行以下操作：\n"
            "1. 克隆或更新基础设施 Git 仓库\n"
            "2. 确认目标 Chart 路径和当前 values 配置\n"
            "3. 列出需要修改的配置项\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return prepare_repo


def _build_update_values_fn(infra_deploy_agent: Agent):
    """构建 Values 更新步骤。"""

    async def update_values(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await infra_deploy_agent.arun(
            f"基于上一步的分析结果：\n{previous[:1000]}\n\n"
            "请执行以下操作：\n"
            "1. 根据需求更新 Helm values.yaml\n"
            "2. 显示变更内容（git diff）\n"
            "3. 提交变更并推送到远端仓库\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return update_values


def _build_sync_argocd_fn(infra_deploy_agent: Agent):
    """构建 ArgoCD 同步步骤。"""

    async def sync_argocd(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await infra_deploy_agent.arun(
            f"变更已推送到 Git 仓库：\n{previous[:1000]}\n\n"
            "请执行以下操作：\n"
            "1. 确认 ArgoCD Application 是否已存在，不存在则创建\n"
            "2. 触发 ArgoCD 同步\n"
            "3. 等待同步完成，检查应用状态\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return sync_argocd


def _build_verify_deploy_fn(maintenance_agent: Agent):
    """构建部署验证步骤。"""

    async def verify_deploy(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await maintenance_agent.arun(
            f"组件已部署：\n{previous[:1000]}\n\n"
            "请验证：\n"
            "1. 相关 Pod 是否全部 Running\n"
            "2. Service 是否正常暴露\n"
            "3. 如果是监控组件，检查指标是否正常采集\n"
            "4. 如果是日志组件，检查日志是否正常写入\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return verify_deploy


def create_component_deploy_workflow(
    infra_deploy_agent: Agent,
    maintenance_agent: Agent,
) -> Workflow:
    """创建通用组件部署工作流。

    流程: 仓库准备 → 更新 Values → 提交推送 → ArgoCD 同步 → 验证部署
    """
    return Workflow(
        name="ComponentDeploy",
        description="通用 GitOps 组件部署工作流",
        steps=[
            Step(
                name="prepare_repo",
                description="克隆/更新 Git 仓库，分析部署需求",
                executor=_build_prepare_repo_fn(infra_deploy_agent),
                timeout_seconds=120,
            ),
            Step(
                name="update_values",
                description="更新 Helm Values 配置",
                executor=_build_update_values_fn(infra_deploy_agent),
                requires_confirmation=True,
                confirmation_message="Values 配置已生成，请确认变更内容后继续提交到 Git 仓库",
                timeout_seconds=120,
                add_workflow_history=True,
            ),
            Step(
                name="sync_argocd",
                description="创建/同步 ArgoCD Application",
                executor=_build_sync_argocd_fn(infra_deploy_agent),
                requires_confirmation=True,
                confirmation_message="即将触发 ArgoCD 同步，请确认是否继续？",
                timeout_seconds=600,
                add_workflow_history=True,
            ),
            Step(
                name="verify_deployment",
                description="验证组件部署状态",
                executor=_build_verify_deploy_fn(maintenance_agent),
                timeout_seconds=300,
                add_workflow_history=True,
            ),
        ],
    )
