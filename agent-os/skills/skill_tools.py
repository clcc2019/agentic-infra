"""
Skill tool functions - tools for Agent invocation.

Provides three tools:
1. get_skill_instructions - load full Skill instructions (SKILL.md body)
2. get_skill_reference - load reference docs
3. get_skill_script - read or execute scripts
"""

import asyncio
import logging

from agent_os.skills.registry import SkillRegistry

logger = logging.getLogger(__name__)

_registry: SkillRegistry | None = None


def bind_registry(registry: SkillRegistry) -> None:
    global _registry
    _registry = registry
    logger.debug("SkillRegistry bound to skill_tools")


async def get_skill_instructions(skill_name: str) -> str:
    """Load full diagnosis/operation instructions for a Skill. Call before starting task.

    Args:
        skill_name: Skill name, e.g. k8s-diagnostic, infra-deploy-guide
    """
    if _registry is None:
        return "Error: Skills not initialized"
    instructions = _registry.get_instructions(skill_name)
    if instructions is None:
        available = _registry.get_skill_names()
        return f"Error: skill '{skill_name}' not found. Available: {available}"
    return instructions


async def get_skill_reference(skill_name: str, reference_path: str) -> str:
    """Load Skill reference doc (thresholds, best practices, config templates, etc.).

    Args:
        skill_name: Skill name
        reference_path: Reference path, e.g. thresholds.md
    """
    if _registry is None:
        return "Error: Skills not initialized"
    normalized = reference_path
    if normalized.startswith("references/"):
        normalized = normalized[len("references/"):]
    content = _registry.get_reference(skill_name, normalized)
    if content is None:
        refs = _registry.list_references(skill_name)
        return f"Error: reference '{reference_path}' not found. Available: {refs}"
    return content


async def get_skill_script(
    skill_name: str,
    script_path: str,
    execute: bool = False,
    args: str = "",
    timeout: int = 30,
) -> str:
    """Read or execute a Skill script.

    execute=True runs script and returns output; execute=False returns script content.

    Args:
        skill_name: Skill name
        script_path: Script path, e.g. diagnose.sh
        execute: Whether to execute the script
        args: Space-separated argument string
        timeout: Execution timeout in seconds
    """
    if _registry is None:
        return "Error: Skills not initialized"
    normalized = script_path
    if normalized.startswith("scripts/"):
        normalized = normalized[len("scripts/"):]

    if execute:
        args_list = args.split() if args else None
        return await _registry.execute_script(skill_name, normalized, args_list, timeout)
    else:
        content = _registry.get_script_content(skill_name, normalized)
        if content is None:
            scripts = _registry.list_scripts(skill_name)
            return f"Error: script '{script_path}' not found. Available: {scripts}"
        return content


def get_skill_tool_functions() -> list:
    """Return list of all Skill tool functions for Agent tools."""
    return [get_skill_instructions, get_skill_reference, get_skill_script]
