"""
Prompts 模块 - 分层 prompt 构建器。

层次结构：
1. Identity Layer — 角色定义
2. Behavior Layer — 行为规则
3. Tools Layer — 工具使用策略
4. Skills Layer — 按需注入的 Skill 指令
5. Context Layer — 运行时上下文
"""

from agent_os.prompts.builder import PromptBuilder

__all__ = ["PromptBuilder"]
