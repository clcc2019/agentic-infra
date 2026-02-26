"""
Skills module - progressively loaded Agent diagnosis/ops skills.

Integration pattern (ref: xops-agent):
1. Registry auto-discovers SKILL.md, loads name + description
2. Match relevant Skills by query keywords
3. Matched Skill content injected into Agent system prompt
4. Skill tool functions (instructions/reference/script) registered to Agent tools

Usage:
    from agent_os.skills import get_skill_registry, match_skills_for_query

    registry = get_skill_registry()
    matched = match_skills_for_query("cluster bootstrap deploy ArgoCD")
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

# Default Skills search dirs: project skills/ + ~/.cursor/skills/
_DEFAULT_SKILLS_DIRS = [
    Path(__file__).parent,  # built-in skills under agent-os/skills/
    Path.home() / ".cursor" / "skills",  # Cursor global skills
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
