"""Skills Layer — 按需注入匹配到的 Skill 内容到 prompt。"""

import logging
from agent_os.skills.registry import get_registry

logger = logging.getLogger(__name__)

MAX_SKILL_CONTENT_LENGTH = 4000


def _compress_skill_content(content: str) -> str:
    """压缩 Skill 内容以适应 token 限制。"""
    if len(content) <= MAX_SKILL_CONTENT_LENGTH:
        return content
    return content[:MAX_SKILL_CONTENT_LENGTH] + "\n\n...(内容已截断，使用 get_skill_instructions 获取完整版本)"


def _load_skill_content(skill_name: str) -> str | None:
    """加载 Skill 的 SKILL.md body 内容。"""
    registry = get_registry()
    return registry.get_instructions(skill_name)


def build_skills_layer(available_skills: list[str]) -> str:
    """构建 Skills prompt 层。

    将匹配到的 Skill 内容内联到 system prompt 中。
    """
    if not available_skills:
        return ""

    sections = ["## 已激活的 Skills\n"]
    sections.append("以下 Skills 与当前任务相关，请参考其中的指导步骤：\n")

    loaded_count = 0
    for skill_name in available_skills:
        content = _load_skill_content(skill_name)
        if content:
            compressed = _compress_skill_content(content)
            sections.append(f'<skill name="{skill_name}">')
            sections.append(compressed)
            sections.append("</skill>\n")
            loaded_count += 1
        else:
            logger.warning("Skill '%s' matched but content not found", skill_name)

    if loaded_count == 0:
        return ""

    sections.append("### Skills 执行指南")
    sections.append("1. 优先按上述 Skill 指令中的步骤执行")
    sections.append("2. 使用 `get_skill_script(skill_name, script, execute=True)` 采集实时数据")
    sections.append("3. 使用 `get_skill_reference(skill_name, ref)` 获取阈值和配置参考")
    sections.append("4. 如需更多详情，使用 `get_skill_instructions(skill_name)` 获取完整指令")

    return "\n".join(sections)
