"""Context Layer - runtime context injection."""


def build_context_layer(context: dict) -> str:
    if not context:
        return ""

    sections = ["## Current Context\n"]

    if "clusters" in context:
        sections.append("### Cluster Info")
        for cluster in context["clusters"]:
            sections.append(f"- {cluster}")

    if "target_cluster" in context:
        sections.append(f"\n### Target Cluster: {context['target_cluster']}")

    if "target_namespace" in context:
        sections.append(f"### Target Namespace: {context['target_namespace']}")

    if "user" in context:
        sections.append(f"\n### Operator: {context['user']}")

    if "environment" in context:
        sections.append(f"### Environment: {context['environment']}")

    if "reminders" in context:
        sections.append("\n### Reminders")
        for reminder in context["reminders"]:
            sections.append(f"- {reminder}")

    return "\n".join(sections)
