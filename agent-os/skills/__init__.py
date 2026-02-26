"""
Skills 模块 - 渐进式加载的 Agent 诊断/运维技能。

集成模式（参考 xops-agent）：
1. Registry 自动发现 SKILL.md，加载 name + description
2. 按 query 关键词匹配相关 Skills
3. 匹配到的 Skill 内容注入 Agent system prompt
4. Skill 工具函数（instructions/reference/script）注册到 Agent tools

使用方式:
    from agent_os.skills import get_skill_registry, match_skills_for_query

    registry = get_skill_registry()
    matched = match_skills_for_query("集群初始化部署 ArgoCD")
    summary = registry.get_skills_summary()
"""

import logging
from pathlib import Path

from agent_os.skills.registry import (
    SkillMetadata,
    SkillRegistry,
    get_registry,
    parse_skill_frontmatter,
    reset_registry,
)

logger = logging.getLogger(__name__)

# 默认 Skills 搜索目录：项目内 skills/ + ~/.cursor/skills/
_DEFAULT_SKILLS_DIRS = [
    Path(__file__).parent,  # agent-os/skills/ 下的内置 skills
    Path.home() / ".cursor" / "skills",  # Cursor 全局 skills
]


def get_skill_registry() -> SkillRegistry:
    return get_registry(_DEFAULT_SKILLS_DIRS)


def match_skills_for_query(query: str, max_results: int = 3) -> list[str]:
    registry = get_registry(_DEFAULT_SKILLS_DIRS)
    return registry.match_skills(query, max_results)


def get_skills_summary() -> str:
    registry = get_registry(_DEFAULT_SKILLS_DIRS)
    return registry.get_skills_summary()


def is_skills_available() -> bool:
    registry = get_registry(_DEFAULT_SKILLS_DIRS)
    return len(registry.get_all_skills()) > 0


def list_available_skills() -> dict[str, str]:
    registry = get_registry(_DEFAULT_SKILLS_DIRS)
    return {name: meta.description for name, meta in registry.get_all_skills().items()}


__all__ = [
    "SkillRegistry",
    "SkillMetadata",
    "get_skill_registry",
    "match_skills_for_query",
    "get_skills_summary",
    "is_skills_available",
    "list_available_skills",
    "get_registry",
    "reset_registry",
    "parse_skill_frontmatter",
]
