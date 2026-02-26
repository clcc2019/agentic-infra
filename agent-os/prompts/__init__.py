"""
Prompts module - layered prompt builder.

Layer structure:
1. Identity Layer - role definition
2. Behavior Layer - behavior rules
3. Tools Layer - tool usage strategy
4. Skills Layer - on-demand Skill instructions
5. Context Layer - runtime context
"""

from agent_os.prompts.builder import PromptBuilder

__all__ = ["PromptBuilder"]
