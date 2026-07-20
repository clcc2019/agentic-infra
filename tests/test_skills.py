from pathlib import Path

from agentic_infra.skills import SkillRegistry


def write_skill(root: Path, name: str, description: str) -> None:
    directory = root / name
    directory.mkdir()
    (directory / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n# Instructions\n",
        encoding="utf-8",
    )


def test_registry_discovers_and_matches_skills(tmp_path: Path) -> None:
    write_skill(tmp_path, "k8s-diagnostic", "Diagnose Kubernetes Pod failures and 节点故障。")
    write_skill(tmp_path, "middleware-ops", "Operate Redis and Kafka middleware.")

    registry = SkillRegistry([tmp_path])

    assert [skill.name for skill in registry.all()] == ["k8s-diagnostic", "middleware-ops"]
    assert registry.match("排查 Kubernetes Pod CrashLoopBackOff")[0].name == "k8s-diagnostic"
    assert registry.match("检查节点故障")[0].name == "k8s-diagnostic"
    assert registry.match("upgrade Redis", limit=1)[0].name == "middleware-ops"


def test_registry_skips_invalid_skill(tmp_path: Path) -> None:
    invalid = tmp_path / "invalid"
    invalid.mkdir()
    (invalid / "SKILL.md").write_text("# no frontmatter\n", encoding="utf-8")

    assert SkillRegistry([tmp_path]).all() == ()
