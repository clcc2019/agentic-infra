from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

_FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---(?:\s*\n|$)", re.DOTALL)
_ENGLISH_TOKEN = re.compile(r"[a-zA-Z][a-zA-Z0-9.+_-]{2,}")
_CHINESE_TOKEN = re.compile(r"[\u4e00-\u9fff]{2,}")
_STOPWORDS = {
    "and",
    "for",
    "from",
    "other",
    "skill",
    "supports",
    "the",
    "this",
    "use",
    "using",
    "when",
    "with",
    "分析",
    "问题",
    "使用",
    "支持",
    "查询",
    "检查",
    "状态",
    "用于",
    "运维",
    "部署",
    "进行",
}


@dataclass(frozen=True, slots=True)
class Skill:
    name: str
    description: str
    path: Path

    @property
    def instructions_path(self) -> Path:
        return self.path / "SKILL.md"

    @property
    def keywords(self) -> tuple[str, ...]:
        text = f"{self.name.replace('-', ' ')} {self.description}"
        chinese_sequences = _CHINESE_TOKEN.findall(text)
        chinese_tokens = list(chinese_sequences)
        for sequence in chinese_sequences:
            for size in range(2, min(4, len(sequence)) + 1):
                chinese_tokens.extend(sequence[index : index + size] for index in range(len(sequence) - size + 1))
        tokens = [*_ENGLISH_TOKEN.findall(text.lower()), *chinese_tokens]
        return tuple(dict.fromkeys(token for token in tokens if token not in _STOPWORDS))


def parse_skill(path: Path) -> Skill | None:
    skill_file = path / "SKILL.md"
    try:
        content = skill_file.read_text(encoding="utf-8")
        match = _FRONTMATTER.match(content)
        if not match:
            raise ValueError("missing YAML frontmatter")
        metadata = yaml.safe_load(match.group(1)) or {}
        name = str(metadata.get("name", "")).strip()
        description = str(metadata.get("description", "")).strip()
        if not name or not description:
            raise ValueError("frontmatter requires name and description")
        if set(metadata) != {"name", "description"}:
            unsupported = sorted(set(metadata) - {"name", "description"})
            logger.warning("Skill %s has unsupported frontmatter fields: %s", path, unsupported)
        if name != path.name:
            raise ValueError(f"skill name '{name}' must match directory '{path.name}'")
        return Skill(name=name, description=description, path=path.resolve())
    except (OSError, ValueError, yaml.YAMLError) as exc:
        logger.warning("Skipping invalid skill %s: %s", path, exc)
        return None


class SkillRegistry:
    """Discover skills and select a small relevant set for each Codex turn."""

    def __init__(self, directories: list[Path]) -> None:
        self._directories = [Path(directory).expanduser().resolve() for directory in directories]
        self._skills: dict[str, Skill] = {}
        self.reload()

    @property
    def directories(self) -> tuple[Path, ...]:
        return tuple(self._directories)

    def reload(self) -> int:
        discovered: dict[str, Skill] = {}
        for directory in self._directories:
            if not directory.is_dir():
                logger.info("Skills directory does not exist: %s", directory)
                continue
            for child in sorted(directory.iterdir()):
                if child.is_dir() and not child.name.startswith((".", "_")):
                    skill = parse_skill(child)
                    if skill:
                        discovered[skill.name] = skill
        self._skills = discovered
        return len(discovered)

    def all(self) -> tuple[Skill, ...]:
        return tuple(self._skills.values())

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def match(self, query: str, limit: int = 3) -> list[Skill]:
        normalized = query.lower()
        compact = re.sub(r"[\s_-]+", "", normalized)
        ranked: list[tuple[float, str, Skill]] = []
        for skill in self._skills.values():
            score = 0.0
            skill_name = skill.name.replace("-", " ")
            if skill_name in normalized or skill.name.replace("-", "") in compact:
                score += 12
            for keyword in skill.keywords:
                if keyword.lower() in normalized:
                    score += 3 if _CHINESE_TOKEN.fullmatch(keyword) else 1
            if score:
                ranked.append((score, skill.name, skill))
        ranked.sort(key=lambda item: (-item[0], item[1]))
        return [item[2] for item in ranked[:limit]]

    def status(self) -> dict[str, object]:
        return {
            "total": len(self._skills),
            "directories": [str(path) for path in self._directories],
            "skills": [
                {
                    "name": skill.name,
                    "description": skill.description,
                    "path": str(skill.instructions_path),
                    "has_scripts": (skill.path / "scripts").is_dir(),
                    "has_references": (skill.path / "references").is_dir(),
                }
                for skill in self._skills.values()
            ],
        }
