"""AGY-OS Lightweight Git Governor (极简轻拦截 Git 治理内核)."""
from __future__ import annotations

import logging
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union

logger = logging.getLogger(__name__)

MAIN_BRANCH_NAMES = frozenset({"main", "master", "develop", "dev"})
SECRET_FILE_NAMES = frozenset({
    ".env", ".env.local", ".env.production", ".env.secret",
    "id_rsa", "id_ed25519", "credentials.json", "secrets.json",
})
SECRET_EXTENSIONS = (".key", ".pem", ".p12", ".pfx")
DEFAULT_STALE_BRANCH_DAYS = 14


def _run_git(args: List[str], cwd: Path, timeout: float = 1.5) -> Tuple[int, str, str]:
    try:
        res = subprocess.run(
            ["git", *args], cwd=str(cwd), capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
        return res.returncode, res.stdout, res.stderr
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
        logger.debug("git %s 失败 [%s]: %s", " ".join(args), cwd, exc)
        return -1, "", str(exc)


def detect_sensitive_paths(paths: List[str]) -> List[str]:
    hits: List[str] = []
    for raw in paths:
        norm = raw.strip().strip('"').replace("\\", "/")
        if not norm:
            continue
        name = Path(norm).name.lower()
        if name.endswith((".example", ".sample", ".template")):
            continue
        if name in SECRET_FILE_NAMES or name.endswith(SECRET_EXTENSIONS):
            hits.append(norm)
    return sorted(set(hits))


def inspect_git_health(
    repo_dir: Union[str, Path],
    *,
    stale_days: int = DEFAULT_STALE_BRANCH_DAYS,
    check_stale_branches: bool = True,
) -> Dict[str, Any]:
    target = Path(repo_dir).resolve()
    base: Dict[str, Any] = {
        "is_repo": False, "branch": "none", "is_clean": True,
        "dirty_count": 0, "staged_count": 0, "unstaged_count": 0,
        "untracked_count": 0, "recent_commit": "", "has_remote": False,
        "remotes": [], "upstream": "", "ahead": 0, "behind": 0,
        "stale_branches": [], "warnings": [], "health": "NONE",
    }
    if not (target / ".git").exists():
        return base
    rc, out, _ = _run_git(["status", "--porcelain=v2", "--branch"], target)
    if rc != 0:
        base.update({"is_repo": True, "branch": "git_error", "warnings": ["Git 状态探测异常"], "health": "YELLOW"})
        return base
    branch, upstream = "HEAD", ""
    ahead = behind = dirty = staged = unstaged = untracked = 0
    for line in out.splitlines():
        if line.startswith("# branch.head "):
            h = line[14:].strip()
            branch = "HEAD" if not h or h == "(detached)" else h
        elif line.startswith("# branch.upstream "):
            upstream = line[18:].strip()
        elif line.startswith("# branch.ab "):
            parts = line[12:].split()
            if len(parts) >= 2:
                ahead, behind = abs(int(parts[0])), abs(int(parts[1]))
        elif line.startswith(("1 ", "2 ")):
            dirty += 1
            xy = line.split(" ", 2)[1]
            if len(xy) >= 2:
                staged += int(xy[0] != ".")
                unstaged += int(xy[1] != ".")
        elif line.startswith("u "):
            dirty += 1
            unstaged += 1
        elif line.startswith("? "):
            dirty += 1
            untracked += 1
    l_rc, l_out, _ = _run_git(["log", "-1", "--oneline"], target)
    r_rc, r_out, _ = _run_git(["remote"], target)
    remotes = [r.strip() for r in r_out.splitlines() if r.strip()] if r_rc == 0 else []
    stale: List[str] = []
    if check_stale_branches:
        b_rc, b_out, _ = _run_git(["for-each-ref", "--format=%(refname:short)|%(committerdate:unix)", "refs/heads/"], target)
        if b_rc == 0:
            cutoff = time.time() - stale_days * 86400
            for row in b_out.splitlines():
                if "|" not in row:
                    continue
                bn, ts_s = row.rsplit("|", 1)
                bn = bn.strip()
                if bn in MAIN_BRANCH_NAMES:
                    continue
                try:
                    if float(ts_s) < cutoff:
                        stale.append(bn)
                except ValueError as exc:
                    logger.debug("非法分支时间戳 [%s]: %s", row, exc)
    warnings: List[str] = []
    if dirty > 0:
        warnings.append(f"工作区有 {dirty} 项未提交变更 (暂存{staged}/修改{unstaged}/未跟踪{untracked})")
    if not remotes:
        warnings.append("未配置远端备份 (git remote 为空)")
    elif ahead > 0:
        warnings.append(f"本地领先远端 {ahead} 个提交未推送 (git push)")
    if behind > 0:
        warnings.append(f"本地落后远端 {behind} 个提交 (建议 git pull --rebase)")
    if stale:
        warnings.append(f"存在 {len(stale)} 个超 {stale_days} 天未活跃分支: {', '.join(stale[:3])}")
    return {
        "is_repo": True, "branch": branch, "is_clean": dirty == 0,
        "dirty_count": dirty, "staged_count": staged, "unstaged_count": unstaged,
        "untracked_count": untracked, "recent_commit": l_out.strip() if l_rc == 0 else "",
        "has_remote": bool(remotes), "remotes": remotes, "upstream": upstream,
        "ahead": ahead, "behind": behind, "stale_branches": stale,
        "warnings": warnings, "health": "GREEN" if not warnings else "YELLOW",
    }


def create_checkpoint_commit(
    repo_dir: Union[str, Path], message: str, *, skip_hooks: bool = False, stage_all: bool = True
) -> Dict[str, Any]:
    target = Path(repo_dir).resolve()
    health = inspect_git_health(target, check_stale_branches=False)
    if not health["is_repo"]:
        return {"committed": False, "skipped": True, "reason": "not_a_git_repo"}
    if health["is_clean"]:
        return {"committed": False, "skipped": True, "reason": "working_tree_clean", "branch": health["branch"]}
    s_rc, s_out, _ = _run_git(["-c", "core.quotepath=false", "status", "--porcelain"], target)
    if s_rc == 0:
        cands = [ln[3:].split(" -> ", 1)[-1].strip() for ln in s_out.splitlines() if len(ln) >= 4]
        hits = detect_sensitive_paths(cands)
        if hits:
            return {"committed": False, "blocked": True, "reason": "sensitive_files_detected", "sensitive_files": hits}
    if stage_all:
        a_rc, a_out, a_err = _run_git(["add", "-A"], target, timeout=5.0)
        if a_rc != 0:
            return {"committed": False, "error": (a_err or a_out).strip()}
    msg = (message or "chore: checkpoint").strip()
    cmd = ["commit", "-m", msg] + (["--no-verify"] if skip_hooks else [])
    c_rc, c_out, c_err = _run_git(cmd, target, timeout=15.0)
    if c_rc != 0:
        return {"committed": False, "error": (c_err or c_out).strip()}
    sh_rc, sh_out, _ = _run_git(["rev-parse", "--short", "HEAD"], target)
    return {
        "committed": True, "commit_sha": sh_out.strip() if sh_rc == 0 else "",
        "branch": health["branch"], "message": msg, "files_committed": health["dirty_count"],
    }


def format_preflight_git_lines(git_info: Dict[str, Any]) -> List[str]:
    branch = git_info.get("branch", "none")
    is_clean = git_info.get("is_clean", True)
    dirty_n = git_info.get("dirty_count", 0)
    wt = "干净" if is_clean else (f"存在 {dirty_n} 项未提交变更" if dirty_n else "存在未提交变更")
    rem = ""
    if git_info.get("is_repo"):
        if not git_info.get("has_remote"):
            rem = " | 远端 [未配置]"
        else:
            a, b = int(git_info.get("ahead", 0)), int(git_info.get("behind", 0))
            tag = "已同步" if (a == 0 and b == 0) else f"+{a}/-{b}"
            remote_name = (git_info.get("remotes") or ["origin"])[0]
            rem = f" | 远端 [{remote_name}:{tag}]"
    lines = [f"Git 状态: 分支 [{branch}] | 工作区 [{wt}]{rem}"]
    if git_info.get("recent_commit"):
        lines.append(f"最近提交: {git_info['recent_commit']}")
    for w in (git_info.get("warnings") or [])[:3]:
        lines.append(f"Git 提醒: ⚠️ {w}")
    return lines
