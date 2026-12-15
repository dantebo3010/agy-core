"""
Antigravity 2.0 Embedded Project Manager & Templates
为每个由构建器创建的工程提供独立的、零第三方依赖的本地管理控制台 (manage.py 与 项目管理.bat)
以及 Antigravity 2.0 官方 Stop Hook 自动变更检测与章节沉淀快照引擎。
"""
from importlib.resources import files
import hashlib
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

_TEMPLATES_PKG = "agy_builder.templates"


def _read_template(filename: str) -> str:
    try:
        return files(_TEMPLATES_PKG).joinpath(filename).read_text(encoding="utf-8")
    except Exception:
        return (Path(__file__).resolve().parent / "templates" / filename).read_text(encoding="utf-8")


def get_manage_py_content() -> str:
    return _read_template("manage_template.py")


def get_post_turn_audit_content() -> str:
    return _read_template("post_turn_audit_template.py")


def get_security_interceptor_content() -> str:
    return _read_template("security_interceptor_template.py")


def get_batch_script_content() -> str:
    return _read_template("manage_console.bat")


def get_lifecycle_skill_content() -> str:
    return _read_template("lifecycle_skill.md")


def get_antigravityignore_content() -> str:
    return _read_template("antigravityignore.tmpl")


MANAGE_PY_TEMPLATE = get_manage_py_content()
POST_TURN_AUDIT_TEMPLATE = get_post_turn_audit_content()
SECURITY_INTERCEPTOR_TEMPLATE = get_security_interceptor_content()
BATCH_SCRIPT_TEMPLATE = get_batch_script_content()
LIFECYCLE_SKILL_MD = get_lifecycle_skill_content()
ANTIGRAVITYIGNORE_TEMPLATE = get_antigravityignore_content()

# 空白模板严格派生文件清单（单一真理源：漂移守护单测与 sync-blank-template 共同引用）
STRICT_BLANK_TEMPLATE_FILES: List[Tuple[str, Callable[[], str]]] = [
    ("scripts/security_interceptor.py", get_security_interceptor_content),
    (".agents/scripts/security_interceptor.py", get_security_interceptor_content),
    ("scripts/post_turn_audit.py", get_post_turn_audit_content),
    (".agents/scripts/post_turn_audit.py", get_post_turn_audit_content),
    ("manage.py", get_manage_py_content),
    ("项目管理.bat", get_batch_script_content),
    (".antigravityignore", get_antigravityignore_content),
    (".agents/skills/project-lifecycle/SKILL.md", get_lifecycle_skill_content),
]


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n")


def locate_blank_template(custom_dir: Optional[Union[str, Path]] = None) -> Optional[Path]:
    """定位《反重力标准空白工程模板》物理根目录（需包含 .agents/template_manifest.json）。"""
    candidates: List[Path] = []
    if custom_dir:
        candidates.append(Path(custom_dir).expanduser())
    if os.environ.get("AGY_BLANK_TEMPLATE_DIR"):
        candidates.append(Path(os.environ["AGY_BLANK_TEMPLATE_DIR"]).expanduser())
    repo_parent = Path(__file__).resolve().parents[2]
    candidates.append(repo_parent / "反重力标准空白工程模板")
    candidates.append(Path.home() / "Desktop" / "反重力标准空白工程模板")
    for p in candidates:
        if (p / ".agents" / "template_manifest.json").is_file():
            return p
    return None


def sync_blank_template(
    template_dir: Optional[Union[str, Path]] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """将 embedded_manager 的 8 个严格派生文件原子同步至《反重力标准空白工程模板》。"""
    from .atomic_fs import atomic_write_text

    tpl_root = locate_blank_template(custom_dir=template_dir)
    if tpl_root is None:
        return {
            "success": False,
            "error": "未找到有效的《反重力标准空白工程模板》目录（缺少 .agents/template_manifest.json）",
            "template_dir": str(template_dir) if template_dir else None,
            "dry_run": dry_run,
            "updated": [],
            "unchanged": [],
        }

    updated: List[str] = []
    unchanged: List[str] = []
    for rel_path, loader in STRICT_BLANK_TEMPLATE_FILES:
        target = tpl_root / rel_path
        expected = _normalize_newlines(loader())
        actual = _normalize_newlines(target.read_text(encoding="utf-8")) if target.is_file() else None
        if actual == expected:
            unchanged.append(rel_path)
            continue
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_text(target, expected)
        updated.append(rel_path)

    return {
        "success": True,
        "template_dir": str(tpl_root),
        "dry_run": dry_run,
        "updated": updated,
        "unchanged": unchanged,
        "total": len(STRICT_BLANK_TEMPLATE_FILES),
    }


THIN_MANAGE_MARKER = "AGY_THIN_MANAGE_STUB_V1"

_THIN_MANAGE_PY_TEMPLATE = '''#!/usr/bin/env python3
"""AGY-OS Thin Project Manager Stub (AGY_THIN_MANAGE_STUB_V1).

底座单一真理源委托薄壳：底座更新即全局即时生效。
如需离线无底座环境独立运行，可使用 `python -m agy_builder.gatekeeper sync-template` 同步标准厚壳。
"""
import sys
from pathlib import Path


def main() -> int:
    try:
        from agy_builder.runtime_manage import run_project_manager
    except ImportError:
        print("❌ 未检测到全局 agy-core 底座，请先安装 agy-core 或同步 standalone 厚壳 manage.py。")
        return 1
    return run_project_manager(Path(__file__).resolve().parent, sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
'''


def get_thin_manage_py_content() -> str:
    """返回 ~25 行委托至 agy_builder.runtime_manage 的极薄壳 manage.py。"""
    return _THIN_MANAGE_PY_TEMPLATE


def _sha256_short(text: str) -> str:
    return hashlib.sha256(_normalize_newlines(text).encode("utf-8")).hexdigest()[:12]


def compute_template_hashes() -> Dict[str, str]:
    """计算 STRICT_BLANK_TEMPLATE_FILES 全部派生模板的标准 SHA-256（前 12 位）。"""
    return {rel: _sha256_short(loader()) for rel, loader in STRICT_BLANK_TEMPLATE_FILES}


def audit_project_drift(project_dir: Union[str, Path]) -> Dict[str, Any]:
    """审计单个业务工程相对于底座模板的静态副本漂移状态。"""
    root = Path(project_dir).expanduser().resolve()
    expected_hashes = compute_template_hashes()
    drifted: List[str] = []
    missing: List[str] = []
    synced: List[str] = []
    manage_mode = "missing"
    manage_lines = 0

    for rel_path, expected_hash in expected_hashes.items():
        fp = root / rel_path
        if not fp.is_file():
            missing.append(rel_path)
            continue
        try:
            content = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            drifted.append(rel_path)
            continue

        if rel_path == "manage.py":
            manage_lines = len(content.splitlines())
            if THIN_MANAGE_MARKER in content:
                manage_mode = "thin"
                synced.append(rel_path)
                continue
            if _sha256_short(content) == expected_hash:
                manage_mode = "synced_standalone"
                synced.append(rel_path)
            else:
                manage_mode = "drifted"
                drifted.append(rel_path)
            continue

        if _sha256_short(content) == expected_hash:
            synced.append(rel_path)
        else:
            drifted.append(rel_path)

    return {
        "project_dir": str(root),
        "manage_mode": manage_mode,
        "manage_lines": manage_lines,
        "synced": synced,
        "drifted": drifted,
        "missing": missing,
        "drift_count": len(drifted),
    }


_CACHED_MANAGE_HASH: Optional[str] = None


def check_manage_py_drift_fast(project_dir: Union[str, Path]) -> Optional[str]:
    """<3ms 单文件轻量漂移探针（供 PreInvocation 使用）；无漂移或薄壳返回 None。"""
    global _CACHED_MANAGE_HASH
    try:
        manage_fp = Path(project_dir).expanduser() / "manage.py"
        if not manage_fp.is_file():
            return None
        content = manage_fp.read_text(encoding="utf-8", errors="replace")
        if THIN_MANAGE_MARKER in content:
            return None
        if _CACHED_MANAGE_HASH is None:
            _CACHED_MANAGE_HASH = _sha256_short(get_manage_py_content())
        if _sha256_short(content) == _CACHED_MANAGE_HASH:
            return None
        return (
            "💡 [模板漂移提醒] 当前工程 `manage.py` 与底座模板存在版本漂移，"
            "可按需运行 `python -m agy_builder.gatekeeper sync-template` 同步。"
        )
    except OSError:
        return None
