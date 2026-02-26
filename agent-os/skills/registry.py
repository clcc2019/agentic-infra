"""
Skills registry - auto-discovery, keyword matching, progressive loading, hot reload.

Pluggable design:
1. Multi-dir scan: built-in skills/ + ~/.cursor/skills/ + user custom dirs
2. Hot load: add new dirs or trigger reload at runtime, no restart
3. Smart matching: match query -> skills via frontmatter keywords
4. Progressive loading: Discovery -> Activation -> Execution

SKILL.md frontmatter format:
```yaml
---
name: my-skill
description: Function description and trigger scenarios
allowed-tools: tool_a tool_b
---
```
"""

import asyncio
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)


@dataclass
class SkillMetadata:
    name: str
    description: str
    path: Path
    allowed_tools: list[str] = field(default_factory=list)
    trigger_keywords: list[str] = field(default_factory=list)
    source_dir: str = ""

    def __post_init__(self):
        if not self.trigger_keywords:
            self.trigger_keywords = self._extract_keywords()

    def _extract_keywords(self) -> list[str]:
        if not self.description:
            return []
        english_words = re.findall(r"\b[a-zA-Z]{3,}\b", self.description.lower())
        chinese_words = re.findall(r"[\u4e00-\u9fff]{2,}", self.description)

        stopwords = {
            "the", "and", "for", "with", "this", "that", "from", "are", "was",
            "use", "when", "user", "used", "using", "can", "may", "will",
            "用于", "进行", "支持", "通过", "以及", "或者", "可以", "需要",
            "问题", "分析", "诊断", "查询", "检查", "获取", "状态",
        }
        keywords = []
        for word in english_words + chinese_words:
            if word.lower() not in stopwords and len(word) >= 2:
                keywords.append(word.lower())
        return list(dict.fromkeys(keywords))


def parse_skill_frontmatter(skill_file: Path) -> SkillMetadata | None:
    try:
        content = skill_file.read_text(encoding="utf-8")
        match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
        if not match:
            return None
        fm = yaml.safe_load(match.group(1))
        if not fm or not fm.get("name") or not fm.get("description"):
            return None
        allowed_tools_str = fm.get("allowed-tools", "")
        allowed_tools = allowed_tools_str.split() if allowed_tools_str else []
        return SkillMetadata(
            name=fm["name"],
            description=str(fm["description"]).strip(),
            path=skill_file.parent,
            allowed_tools=allowed_tools,
            source_dir=str(skill_file.parent.parent),
        )
    except Exception as e:
        logger.error("Failed to parse %s: %s", skill_file, e)
        return None


class SkillRegistry:
    """
    Pluggable Skills registry.

    Supports:
    - Multi-dir scan (built-in + global + custom)
    - Runtime hot-add new dirs / hot-remove
    - Manual reload
    - Query keyword matching
    - Progressive loading (metadata -> instructions -> scripts/references)
    """

    def __init__(self, skills_dirs: list[Path | str] | None = None):
        self._skills_dirs: list[Path] = [Path(d) for d in (skills_dirs or [])]
        self._skills: dict[str, SkillMetadata] = {}
        self._instruction_cache: dict[str, str] = {}
        self._discover_skills()

    # ── Directory management ───────────────────────────────────

    def add_directory(self, directory: str | Path) -> int:
        """Add new Skills directory at runtime. Returns count of newly discovered Skills."""
        path = Path(directory)
        if path in self._skills_dirs:
            return 0
        self._skills_dirs.append(path)
        return self._scan_directory(path)

    def remove_directory(self, directory: str | Path) -> list[str]:
        """Remove Skills directory and all its Skills. Returns removed Skill names."""
        path = Path(directory)
        if path not in self._skills_dirs:
            return []
        self._skills_dirs.remove(path)
        removed = []
        dir_str = str(path)
        for name, meta in list(self._skills.items()):
            if meta.source_dir == dir_str:
                del self._skills[name]
                self._instruction_cache.pop(name, None)
                removed.append(name)
        if removed:
            logger.info("Removed %d skills from %s: %s", len(removed), path, removed)
        return removed

    def reload(self) -> int:
        """Rescan all directories. Returns current total Skill count."""
        self._skills.clear()
        self._instruction_cache.clear()
        self._discover_skills()
        return len(self._skills)

    # ── Discovery ──────────────────────────────────────────────

    def _discover_skills(self) -> None:
        for skills_dir in self._skills_dirs:
            self._scan_directory(skills_dir)
        logger.info(
            "Discovered %d skills from %d directories: %s",
            len(self._skills), len(self._skills_dirs), list(self._skills.keys()),
        )

    def _scan_directory(self, skills_dir: Path) -> int:
        if not skills_dir.exists():
            logger.warning("Skills dir not found: %s", skills_dir)
            return 0
        count = 0
        for sub in skills_dir.iterdir():
            if not sub.is_dir() or sub.name.startswith(("_", ".")):
                continue
            skill_file = sub / "SKILL.md"
            if not skill_file.exists():
                continue
            meta = parse_skill_frontmatter(skill_file)
            if meta:
                if meta.name in self._skills:
                    existing = self._skills[meta.name]
                    logger.debug(
                        "Skill '%s' from %s overrides existing from %s",
                        meta.name, skills_dir, existing.source_dir,
                    )
                self._skills[meta.name] = meta
                count += 1
        if count > 0:
            logger.info("Scanned %s: %d skills found", skills_dir, count)
        return count

    # ── Queries ────────────────────────────────────────────────

    def get_all_skills(self) -> dict[str, SkillMetadata]:
        return self._skills.copy()

    def get_skill(self, name: str) -> SkillMetadata | None:
        return self._skills.get(name)

    def get_skill_names(self) -> list[str]:
        return list(self._skills.keys())

    def get_directories(self) -> list[str]:
        return [str(d) for d in self._skills_dirs]

    def get_skills_summary(self) -> str:
        if not self._skills:
            return ""
        lines = ["## Available Skills\n"]
        lines.append("Use `get_skill_instructions(skill_name)` to load detailed guidance:\n")
        for name, meta in self._skills.items():
            desc = meta.description.split("\n")[0][:200]
            lines.append(f"- **{name}**: {desc}")
        return "\n".join(lines)

    # ── Smart matching ──────────────────────────────────────────

    def match_skills(self, query: str, max_results: int = 3) -> list[str]:
        """Match most relevant Skills by query keywords."""
        if not self._skills:
            return []
        query_lower = query.lower()
        scores: dict[str, float] = {}

        for name, meta in self._skills.items():
            score = 0.0
            if name.replace("-", " ") in query_lower or name.replace("-", "") in query_lower:
                score += 10.0
            for keyword in meta.trigger_keywords:
                if keyword in query_lower:
                    score += 2.0 if re.match(r"[\u4e00-\u9fff]", keyword) else 1.0
            for i in range(len(query_lower) - 2):
                if query_lower[i: i + 3] in meta.description.lower():
                    score += 0.5
            if score > 0:
                scores[name] = score

        sorted_skills = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        result = [name for name, _ in sorted_skills[:max_results]]
        if result:
            logger.debug("Matched skills: %s (scores: %s)", result, dict(sorted_skills[:max_results]))
        return result

    # ── Progressive loading ─────────────────────────────────────

    def get_instructions(self, skill_name: str) -> str | None:
        if skill_name in self._instruction_cache:
            return self._instruction_cache[skill_name]
        meta = self._skills.get(skill_name)
        if not meta:
            return None
        skill_file = meta.path / "SKILL.md"
        if not skill_file.exists():
            return None
        try:
            content = skill_file.read_text(encoding="utf-8")
            body = re.sub(r"^---\s*\n.*?\n---\s*\n?", "", content, flags=re.DOTALL)
            self._instruction_cache[skill_name] = body
            return body
        except Exception as e:
            logger.error("Failed to load instructions for %s: %s", skill_name, e)
            return None

    def get_reference(self, skill_name: str, ref_name: str) -> str | None:
        meta = self._skills.get(skill_name)
        if not meta:
            return None
        ref_file = meta.path / "references" / ref_name
        if not ref_file.exists():
            ref_file = meta.path / "references" / f"{ref_name}.md"
        if not ref_file.exists():
            return None
        try:
            return ref_file.read_text(encoding="utf-8")
        except Exception as e:
            logger.error("Failed to load reference %s: %s", ref_name, e)
            return None

    def get_script_content(self, skill_name: str, script_name: str) -> str | None:
        meta = self._skills.get(skill_name)
        if not meta:
            return None
        script_file = meta.path / "scripts" / script_name
        if not script_file.exists():
            return None
        try:
            return script_file.read_text(encoding="utf-8")
        except Exception as e:
            logger.error("Failed to load script %s: %s", script_name, e)
            return None

    async def execute_script(
        self, skill_name: str, script_name: str, args: list[str] | None = None, timeout: int = 30
    ) -> str:
        meta = self._skills.get(skill_name)
        if not meta:
            return f"Error: skill '{skill_name}' not found"
        script_file = meta.path / "scripts" / script_name
        if not script_file.exists():
            return f"Error: script '{script_name}' not found in skill '{skill_name}'"
        cmd = ["bash", str(script_file)] + (args or [])
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            output = stdout.decode(errors="replace")
            if proc.returncode != 0:
                output += f"\n[stderr] {stderr.decode(errors='replace')}"
            return output
        except asyncio.TimeoutError:
            return f"Error: script execution timed out after {timeout}s"
        except Exception as e:
            return f"Error executing script: {e}"

    def list_references(self, skill_name: str) -> list[str]:
        meta = self._skills.get(skill_name)
        if not meta:
            return []
        refs_dir = meta.path / "references"
        return [f.name for f in refs_dir.iterdir() if f.is_file()] if refs_dir.exists() else []

    def list_scripts(self, skill_name: str) -> list[str]:
        meta = self._skills.get(skill_name)
        if not meta:
            return []
        scripts_dir = meta.path / "scripts"
        return [
            f.name for f in scripts_dir.iterdir()
            if f.is_file() and not f.name.startswith("_")
        ] if scripts_dir.exists() else []

    # ── Status ──────────────────────────────────────────────────

    def get_status(self) -> dict:
        return {
            "total_skills": len(self._skills),
            "directories": [str(d) for d in self._skills_dirs],
            "skills": {
                name: {
                    "description": meta.description.split("\n")[0][:100],
                    "source": meta.source_dir,
                    "allowed_tools": meta.allowed_tools,
                    "has_scripts": bool(self.list_scripts(name)),
                    "has_references": bool(self.list_references(name)),
                }
                for name, meta in self._skills.items()
            },
        }


# ── Global singleton ────────────────────────────────────────────

_registry: SkillRegistry | None = None


def get_registry(skills_dirs: list[Path | str] | None = None) -> SkillRegistry:
    global _registry
    if _registry is None:
        _registry = SkillRegistry(skills_dirs)
    return _registry


def reset_registry() -> None:
    global _registry
    _registry = None
