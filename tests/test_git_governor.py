"""Unit tests for agy_builder.git_governor (Git 轻治理内核)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from agy_builder.git_governor import (
    create_checkpoint_commit,
    detect_sensitive_paths,
    format_preflight_git_lines,
    inspect_git_health,
)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=str(repo),
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _init_repo(repo: Path) -> None:
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "chore: initial commit")


def test_detect_sensitive_paths():
    paths = [
        ".env",
        "config/.env.production",
        ".env.example",
        "certs/private.pem",
        "certs/sample.key.template",
        "src/app.py",
    ]
    hits = detect_sensitive_paths(paths)
    assert hits == [".env", "certs/private.pem", "config/.env.production"]


def test_inspect_git_health_non_repo(tmp_path: Path):
    health = inspect_git_health(tmp_path)
    assert health["is_repo"] is False
    assert health["branch"] == "none"
    assert health["health"] == "NONE"
    assert health["warnings"] == []


def test_inspect_git_health_dirty_and_no_remote(tmp_path: Path):
    _init_repo(tmp_path)
    (tmp_path / "dirty.txt").write_text("hello", encoding="utf-8")

    health = inspect_git_health(tmp_path, check_stale_branches=True)
    assert health["is_repo"] is True
    assert health["is_clean"] is False
    assert health["dirty_count"] == 1
    assert health["untracked_count"] == 1
    assert health["has_remote"] is False
    assert health["health"] == "YELLOW"
    assert any("未提交变更" in w for w in health["warnings"])
    assert any("远端备份" in w for w in health["warnings"])


def test_create_checkpoint_commit_blocks_sensitive_files(tmp_path: Path):
    _init_repo(tmp_path)
    (tmp_path / ".env").write_text("API_KEY=secret\n", encoding="utf-8")

    res = create_checkpoint_commit(tmp_path, message="chore: should block")
    assert res["committed"] is False
    assert res["blocked"] is True
    assert ".env" in res["sensitive_files"]


def test_create_checkpoint_commit_success(tmp_path: Path):
    _init_repo(tmp_path)
    (tmp_path / "feature.py").write_text("x = 1\n", encoding="utf-8")

    res = create_checkpoint_commit(tmp_path, message="feat: add feature", skip_hooks=True)
    assert res["committed"] is True
    assert len(res["commit_sha"]) >= 6
    assert res["files_committed"] == 1

    health = inspect_git_health(tmp_path, check_stale_branches=False)
    assert health["is_clean"] is True


def test_format_preflight_git_lines_handles_missing_remotes_list():
    lines = format_preflight_git_lines({
        "is_repo": True,
        "branch": "master",
        "is_clean": True,
        "has_remote": True,
        "remotes": [],
        "ahead": 0,
        "behind": 0,
        "recent_commit": "abc1234 feat: demo",
        "warnings": [],
    })
    assert any("origin:已同步" in ln for ln in lines)
    assert any("abc1234" in ln for ln in lines)
