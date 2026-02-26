"""Cluster Bootstrap Workflow - full cluster infrastructure initialization.

Orchestrates:
1. Validate cluster connectivity
2. Deploy ArgoCD
3. Deploy monitoring stack (VictoriaMetrics + kube-prometheus-stack)
4. Deploy logging stack (VictoriaLogs)
5. Verify all component status
"""

from __future__ import annotations

from agno.agent import Agent
from agno.workflow import Step, StepOutput, Workflow


def _build_validation_step_fn(maintenance_agent: Agent):
    """Build custom cluster validation step."""

    async def validate_cluster(step_input) -> StepOutput:
        response = await maintenance_agent.arun(
            "Please run the following cluster pre-check:\n"
            "1. Check node status (all Ready)\n"
            "2. Check core components (API Server, etcd, CoreDNS)\n"
            "3. Check resource headroom (CPU/memory at least 30% free)\n"
            "4. Check if monitoring/logging namespaces already exist\n"
            "\nReport any blocking issues."
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=f"Cluster pre-check result:\n{content}")

    return validate_cluster


def _build_verify_all_fn(maintenance_agent: Agent):
    """Build global verification step."""

    async def verify_all(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await maintenance_agent.arun(
            "Verify the following infrastructure components:\n"
            "1. ArgoCD Server Pod running normally\n"
            "2. VictoriaMetrics receiving metrics\n"
            "3. kube-prometheus-stack exporters healthy\n"
            "4. VictoriaLogs receiving logs\n"
            "\nCheck Pod status in each namespace for anomalies.\n"
            f"\nPrevious steps info: {previous[:500]}"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=f"Component verification result:\n{content}")

    return verify_all


def create_cluster_bootstrap_workflow(
    infra_deploy_agent: Agent,
    monitor_agent: Agent,
    logging_agent: Agent,
    maintenance_agent: Agent,
) -> Workflow:
    """Create cluster bootstrap workflow.

    Flow: pre-check -> ArgoCD -> monitoring -> logging -> global verify
    Critical steps require human confirmation.
    """
    return Workflow(
        name="ClusterBootstrap",
        description="Cluster infrastructure bootstrap: deploy ArgoCD, monitoring, logging",
        steps=[
            Step(
                name="validate_cluster",
                description="Validate cluster connectivity and prerequisites",
                executor=_build_validation_step_fn(maintenance_agent),
                max_retries=2,
                timeout_seconds=120,
            ),
            Step(
                name="deploy_argocd",
                description="Deploy ArgoCD GitOps engine",
                agent=infra_deploy_agent,
                requires_confirmation=True,
                confirmation_message="About to deploy ArgoCD to cluster. Confirm to proceed?",
                timeout_seconds=600,
            ),
            Step(
                name="deploy_monitoring",
                description="Deploy VictoriaMetrics + kube-prometheus-stack monitoring",
                agent=infra_deploy_agent,
                requires_confirmation=True,
                confirmation_message="About to deploy monitoring stack (VictoriaMetrics + kube-prometheus-stack). Confirm to proceed?",
                timeout_seconds=600,
                add_workflow_history=True,
            ),
            Step(
                name="deploy_logging",
                description="Deploy VictoriaLogs logging system",
                agent=infra_deploy_agent,
                requires_confirmation=True,
                confirmation_message="About to deploy logging system (VictoriaLogs). Confirm to proceed?",
                timeout_seconds=600,
                add_workflow_history=True,
            ),
            Step(
                name="verify_all_components",
                description="Verify all component run status",
                executor=_build_verify_all_fn(maintenance_agent),
                timeout_seconds=180,
                add_workflow_history=True,
            ),
        ],
    )
