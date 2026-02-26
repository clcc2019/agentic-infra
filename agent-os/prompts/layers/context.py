"""Context Layer — 运行时上下文注入。"""


def build_context_layer(context: dict) -> str:
    if not context:
        return ""

    sections = ["## 当前上下文\n"]

    if "clusters" in context:
        sections.append("### 集群信息")
        for cluster in context["clusters"]:
            sections.append(f"- {cluster}")

    if "target_cluster" in context:
        sections.append(f"\n### 目标集群: {context['target_cluster']}")

    if "target_namespace" in context:
        sections.append(f"### 目标命名空间: {context['target_namespace']}")

    if "user" in context:
        sections.append(f"\n### 操作人: {context['user']}")

    if "environment" in context:
        sections.append(f"### 环境: {context['environment']}")

    if "reminders" in context:
        sections.append("\n### 注意事项")
        for reminder in context["reminders"]:
            sections.append(f"- {reminder}")

    return "\n".join(sections)
