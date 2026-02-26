"""Skills Layer - inject matched Skill content into prompt on demand."""

import logging
from agent_os.skills.registry import get_registry

logger = logging.getLogger(__name__)

MAX_SKILL_CONTENT_LENGTH = 4000


def _compress_skill_content(content: str) -> str:
    """Compress Skill content to fit token limits."""
    if len(content) <= MAX_SKILL_CONTENT_LENGTH:
        return content
    return content[:MAX_SKILL_CONTENT_LENGTH] + "\n\n...(content truncated, use get_skill_instructions for full version)"


def _load_skill_content(skill_name: str) -> str | None:
    """Load SKILL.md body content for a Skill."""
    registry = get_registry()
    return registry.get_instructions(skill_name)


def build_skills_layer(available_skills: list[str]) -> str:
    """Build Skills prompt layer.

    Inlines matched Skill content into system prompt.
    """
    if not available_skills:
        return ""

    sections = ["## Active Skills\n"]
    sections.append("The following Skills are relevant to the current task; follow their guidance:\n")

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

    sections.append("### Skills Execution Guide")
    sections.append("1. Execute steps from the Skill instructions above first")
    sections.append("2. Use `get_skill_script(skill_name, script, execute=True)` to collect live data")
    sections.append("3. Use `get_skill_reference(skill_name, ref)` for thresholds and config reference")
    sections.append("4. Use `get_skill_instructions(skill_name)` for full instructions when needed")

    return "\n".join(sections)
