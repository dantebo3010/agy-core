"""Phase 2 tests for bootstrap_git_repo, generator integration, and lifecycle git CLI."""
import argparse
import json
from pathlib import Path

from agy_builder.commands import lifecycle
from agy_builder.generator import AntigravityProjectGenerator
from agy_builder.git_governor import PRE_COMMIT_MARKER, bootstrap_git_repo
from agy_builder.models import ProjectBuildConfig


def test_bootstrap_git_repo_idempotent_and_preserves_user_gitignore(tmp_path: Path):
    repo = tmp_path / "demo_repo"
    repo.mkdir()
    gi = repo / ".gitignore"
    gi.write_text("# custom\nmy_custom_cache/\n.env\n", encoding="utf-8")

    r1 = bootstrap_git_repo(repo, install_pre_commit=True)
    assert r1["ok"] is True
    assert r1["status"] == "initialized"
    assert r1["initialized"] is True
    assert r1["pre_commit_installed"] is True
    assert r1["pre_commit_status"] == "installed"
    gi_text = gi.read_text(encoding="utf-8")
    assert "my_custom_cache/" in gi_text
    assert ".snapshots/" in gi_text
    assert "*.pem" in gi_text
    assert gi_text.count("\n.env\n") == 1
    hook_bytes = (repo / ".git" / "hooks" / "pre-commit").read_bytes()
    assert b"\r\n" not in hook_bytes
    assert PRE_COMMIT_MARKER.encode("utf-8") in hook_bytes
    assert b'if [ "$RC" -ne 0 ] && [ "$RC" -ne 5 ]; then exit "$RC"; fi' in hook_bytes

    r2 = bootstrap_git_repo(repo, install_pre_commit=True)
    assert r2["ok"] is True
    assert r2["status"] == "already_git"
    assert r2["already_git"] is True
    assert r2["gitignore_added_count"] == 0
    assert r2["pre_commit_installed"] is False
    assert r2["pre_commit_status"] == "already_installed"


def test_bootstrap_preserves_custom_pre_commit_hook(tmp_path: Path):
    repo = tmp_path / "custom_hook_repo"
    repo.mkdir()
    bootstrap_git_repo(repo, install_pre_commit=False)
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/usr/bin/env sh\necho custom\n", encoding="utf-8")

    r = bootstrap_git_repo(repo, install_pre_commit=True)
    assert r["ok"] is True
    assert r["pre_commit_installed"] is False
    assert r["pre_commit_status"] == "preserved_custom"
    assert "echo custom" in hook.read_text(encoding="utf-8")


def test_generator_init_git_fault_tolerant(tmp_path: Path, monkeypatch):
    cfg = ProjectBuildConfig(project_name="FaultDemo", output_dir=str(tmp_path), enable_git_init=True)
    gen = AntigravityProjectGenerator(cfg)
    gen.root_path.mkdir(parents=True, exist_ok=True)

    def _boom(*args, **kwargs):
        raise RuntimeError("git binary unavailable")

    monkeypatch.setattr("agy_builder.git_governor.bootstrap_git_repo", _boom)
    res = gen._init_git_repository()
    assert res["ok"] is False
    assert res["status"] == "failed"
    assert "git binary unavailable" in res["error"]


def test_lifecycle_git_init_and_status_cli(tmp_path: Path, capsys):
    repo = tmp_path / "cli_repo"
    repo.mkdir()

    class _StubGK:
        def _resolve_target_dir(self, target):
            return Path(target).resolve()

    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action")
    lifecycle.register_subparsers(sub)

    args_init = parser.parse_args(["git-init", str(repo), "--json"])
    rc1 = lifecycle.dispatch("git-init", args_init, _StubGK(), argv=["git-init"])
    assert rc1 == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["ok"] is True
    assert out1["status"] == "initialized"

    args_stat = parser.parse_args(["git-status", str(repo), "--json"])
    rc2 = lifecycle.dispatch("git-status", args_stat, _StubGK(), argv=["git-status"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["is_repo"] is True
