"""
Agent dynamic factory - assemble MCP tools + Skills + Prompt from query.

Core idea (ref: xops-agent DiagnosisAgent._create_agent):
1. Analyze query, match relevant Skills
2. Select relevant MCP tool set from MCPRegistry
3. PromptBuilder injects matched Skill content
4. Combine MCP tools + Skill tools -> Agent.tools

Agents are no longer hard-bound to specific MCP Servers;
instead they dynamically discover and assemble by user intent.
"""

from __future__ import annotations

import logging
from typing import Any

from agno.agent import Agent
from agno.tools.mcp import MCPTools

from agent_os.prompts import PromptBuilder
from agent_os.skills import match_skills_for_query, is_skills_available, get_skill_registry
from agent_os.skills.skill_tools import get_skill_tool_functions
from agent_os.tools.mcp_registry import MCPRegistry, get_mcp_registry

logger = logging.getLogger(__name__)


def resolve_tools_for_query(
    query: str,
    mcp_registry: MCPRegistry | None = None,
    role: str = "infra",
    enable_skills: bool = True,
    extra_mcp_tools: list[MCPTools] | None = None,
    domain_skills: list[str] | None = None,
    max_skills: int = 3,
) -> tuple[list[Any], str]:
    """
    Auto-resolve MCP tools + Skills from query, return (tools_list, instructions_str).

    Args:
        query: User query (for matching Skills and MCP)
        mcp_registry: MCP registry (None uses global singleton)
        role: Agent role (for PromptBuilder)
        enable_skills: Whether to enable Skills
        extra_mcp_tools: Extra MCPTools (backward-compat for direct pass)
        domain_skills: Domain default Skills (loaded without query match)
        max_skills: Max matched Skill count

    Returns:
        (all_tools, instructions) - tool list + built prompt
    """
    registry = mcp_registry or get_mcp_registry()
    builder = PromptBuilder(role=role)
    all_tools: list[Any] = []

    # ── Step 1: MCP tools ──────────────────────────────────────
    if query:
        matched_mcp = registry.get_tools_for_query(query)
    else:
        matched_mcp = registry.get_all_mcp_tools()

    all_tools.extend(matched_mcp)

    if extra_mcp_tools:
        seen = {id(t) for t in all_tools}
        for t in extra_mcp_tools:
            if id(t) not in seen:
                all_tools.append(t)
                seen.add(id(t))

    # ── Step 2: Skills ─────────────────────────────────────────
    matched_skills: list[str] = []
    if enable_skills and is_skills_available():
        if query:
            matched_skills = match_skills_for_query(query, max_results=max_skills)

        if domain_skills:
            for ds in domain_skills:
                if ds not in matched_skills:
                    matched_skills.append(ds)

        if matched_skills:
            builder.with_skills(matched_skills)
            all_tools.extend(get_skill_tool_functions())

    # ── Step 3: MCP status summary into prompt ────────────────────
    mcp_summary = registry.get_summary()
    if mcp_summary:
        builder.add_instructions(mcp_summary)

    # ── Step 4: Skills summary into prompt ───────────────────────
    if enable_skills and is_skills_available():
        skill_reg = get_skill_registry()
        skills_summary = skill_reg.get_skills_summary()
        if skills_summary and not matched_skills:
            builder.add_instructions(skills_summary)

    instructions = builder.build()

    logger.info(
        "Resolved for query: %d MCP tools, %d skills matched (%s)",
        len(matched_mcp),
        len(matched_skills),
        matched_skills,
    )

    return all_tools, instructions


def create_dynamic_agent(
    agent_id: str,
    name: str,
    role: str,
    model,
    query: str = "",
    db=None,
    enable_skills: bool = True,
    domain_skills: list[str] | None = None,
    extra_mcp_tools: list[MCPTools] | None = None,
    extra_tools: list | None = None,
    **agent_kwargs,
) -> Agent:
    """
    Create a dynamically assembled Agent with MCP + Skills.

    Unlike static Agents (hardcoded tools and instructions),
    dynamic Agents auto-discover the most relevant tools and knowledge by query.
    """
    all_tools, instructions = resolve_tools_for_query(
        query=query,
        role=role,
        enable_skills=enable_skills,
        domain_skills=domain_skills,
        extra_mcp_tools=extra_mcp_tools,
    )

    if extra_tools:
        all_tools.extend(extra_tools)

    return Agent(
        agent_id=agent_id,
        name=name,
        role=role,
        model=model,
        tools=all_tools,
        instructions=[instructions],
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
        **agent_kwargs,
    )
