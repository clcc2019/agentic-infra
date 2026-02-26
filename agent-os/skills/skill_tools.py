"""
Skill 工具函数 - 供 Agent 调用的工具。

提供三个工具：
1. get_skill_instructions — 加载 Skill 完整指令（SKILL.md body）
2. get_skill_reference — 加载参考文档
3. get_skill_script — 读取或执行脚本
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
    """加载指定 Skill 的完整诊断/操作指令。在开始任务前调用。

    Args:
        skill_name: Skill 名称，如 k8s-diagnostic、infra-deploy-guide
    """
    if _registry is None:
        return "Error: Skills not initialized"
    instructions = _registry.get_instructions(skill_name)
    if instructions is None:
        available = _registry.get_skill_names()
        return f"Error: skill '{skill_name}' not found. Available: {available}"
    return instructions


async def get_skill_reference(skill_name: str, reference_path: str) -> str:
    """加载 Skill 的参考文档（阈值表、最佳实践、配置模板等）。

    Args:
        skill_name: Skill 名称
        reference_path: 参考文档路径，如 thresholds.md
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
    """读取或执行 Skill 的脚本。

    execute=True 时执行脚本并返回输出；execute=False 时返回脚本内容。

    Args:
        skill_name: Skill 名称
        script_path: 脚本路径，如 diagnose.sh
        execute: 是否执行脚本
        args: 空格分隔的参数字符串
        timeout: 执行超时秒数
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
    """返回所有 Skill 工具函数列表，供 Agent tools 使用。"""
    return [get_skill_instructions, get_skill_reference, get_skill_script]
