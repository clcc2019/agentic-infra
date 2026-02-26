"""Component Deploy Workflow - generic GitOps component deployment.

Flow:
1. Clone/update Git repo
2. Update Helm Values
3. Commit and push changes
4. Create/sync ArgoCD Application
5. Verify deployment
"""

from __future__ import annotations

from agno.agent import Agent
from agno.workflow import Step, StepOutput, Workflow


def _build_prepare_repo_fn(infra_deploy_agent: Agent):
    """Build the repo preparation step."""

    async def prepare_repo(step_input) -> StepOutput:
        user_input = step_input.input or ""
        response = await infra_deploy_agent.arun(
            f"User deploy requirements: {user_input}\n\n"
            "Please perform the following:\n"
            "1. Clone or update the infrastructure Git repo\n"
            "2. Confirm target Chart path and current values config\n"
            "3. List config items that need changes\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return prepare_repo


def _build_update_values_fn(infra_deploy_agent: Agent):
    """Build the Values update step."""

    async def update_values(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await infra_deploy_agent.arun(
            f"Based on previous step analysis:\n{previous[:1000]}\n\n"
            "Please perform the following:\n"
            "1. Update Helm values.yaml per requirements\n"
            "2. Show changes (git diff)\n"
            "3. Commit and push to remote repo\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return update_values


def _build_sync_argocd_fn(infra_deploy_agent: Agent):
    """Build the ArgoCD sync step."""

    async def sync_argocd(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await infra_deploy_agent.arun(
            f"Changes pushed to Git repo:\n{previous[:1000]}\n\n"
            "Please perform the following:\n"
            "1. Check if ArgoCD Application exists, create if not\n"
            "2. Trigger ArgoCD sync\n"
            "3. Wait for sync completion, check app status\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return sync_argocd


def _build_verify_deploy_fn(maintenance_agent: Agent):
    """Build the deployment verification step."""

    async def verify_deploy(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await maintenance_agent.arun(
            f"Components deployed:\n{previous[:1000]}\n\n"
            "Please verify:\n"
            "1. All related Pods are Running\n"
            "2. Services are properly exposed\n"
            "3. For monitoring components, check metrics collection\n"
            "4. For logging components, check log ingestion\n"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=content)

    return verify_deploy


def create_component_deploy_workflow(
    infra_deploy_agent: Agent,
    maintenance_agent: Agent,
) -> Workflow:
    """Create generic component deploy workflow.

    Flow: prepare repo -> update Values -> commit/push -> ArgoCD sync -> verify deploy
    """
    return Workflow(
        name="ComponentDeploy",
        description="Generic GitOps component deployment workflow",
        steps=[
            Step(
                name="prepare_repo",
                description="Clone/update Git repo, analyze deploy requirements",
                executor=_build_prepare_repo_fn(infra_deploy_agent),
                timeout_seconds=120,
            ),
            Step(
                name="update_values",
                description="Update Helm Values config",
                executor=_build_update_values_fn(infra_deploy_agent),
                requires_confirmation=True,
                confirmation_message="Values config generated; confirm changes before committing to Git repo",
                timeout_seconds=120,
                add_workflow_history=True,
            ),
            Step(
                name="sync_argocd",
                description="Create/sync ArgoCD Application",
                executor=_build_sync_argocd_fn(infra_deploy_agent),
                requires_confirmation=True,
                confirmation_message="About to trigger ArgoCD sync. Confirm to proceed?",
                timeout_seconds=600,
                add_workflow_history=True,
            ),
            Step(
                name="verify_deployment",
                description="Verify component deployment status",
                executor=_build_verify_deploy_fn(maintenance_agent),
                timeout_seconds=300,
                add_workflow_history=True,
            ),
        ],
    )
