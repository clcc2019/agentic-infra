"""
PromptBuilder - layered Agent system prompt construction.

Build order: identity -> behavior -> tools -> skills -> context
"""

import logging
from agent_os.prompts.layers.identity import build_identity_layer
from agent_os.prompts.layers.behavior import build_behavior_layer
from agent_os.prompts.layers.tools import build_tools_layer
from agent_os.prompts.layers.skills import build_skills_layer
from agent_os.prompts.layers.context import build_context_layer

logger = logging.getLogger(__name__)


class PromptBuilder:
    def __init__(self, role: str = "infra"):
        self._role = role
        self._include_skills = True
        self._loaded_skills: list[str] = []
        self._context: dict = {}
        self._extra_instructions: list[str] = []

    def with_skills(self, skill_names: list[str]) -> "PromptBuilder":
        self._loaded_skills = skill_names
        return self

    def with_context(self, **kwargs) -> "PromptBuilder":
        self._context.update(kwargs)
        return self

    def without_skills(self) -> "PromptBuilder":
        self._include_skills = False
        return self

    def add_instructions(self, text: str) -> "PromptBuilder":
        self._extra_instructions.append(text)
        return self

    def build(self) -> str:
        sections = []

        sections.append(build_identity_layer(self._role))
        sections.append(build_behavior_layer(self._role))
        sections.append(build_tools_layer())

        if self._include_skills and self._loaded_skills:
            skills_section = build_skills_layer(self._loaded_skills)
            if skills_section:
                sections.append(skills_section)

        if self._context:
            sections.append(build_context_layer(self._context))

        for extra in self._extra_instructions:
            sections.append(extra)

        return "\n\n".join(s for s in sections if s)
