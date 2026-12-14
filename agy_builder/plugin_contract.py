"""Plugin entry-point contract validation for agy-core."""

from __future__ import annotations

from importlib.metadata import entry_points
from typing import Any, Dict, List, Protocol, runtime_checkable

CONTRACT_VERSION = 1


@runtime_checkable
class TemplatePluginProtocol(Protocol):
    DASHBOARD_FILENAME: str

    def generate_sources(self, gen: Any) -> List[str]: ...

    def generate_dashboard(self, gen: Any) -> str: ...


@runtime_checkable
class FlylineHandlerProtocol(Protocol):
    def __call__(self, data: Dict[str, Any], target_path: Any) -> Any: ...


def validate_template_plugin(mod: Any) -> List[str]:
    """校验模板插件模块是否满足 agy_core.templates 契约。"""
    errors: List[str] = []
    if not hasattr(mod, "generate_sources") or not callable(getattr(mod, "generate_sources")):
        errors.append("missing callable generate_sources")
    if not hasattr(mod, "generate_dashboard") or not callable(getattr(mod, "generate_dashboard")):
        errors.append("missing callable generate_dashboard")
    if not isinstance(getattr(mod, "DASHBOARD_FILENAME", None), str):
        errors.append("missing str DASHBOARD_FILENAME")
    api_ver = getattr(mod, "CONTRACT_VERSION", CONTRACT_VERSION)
    if api_ver != CONTRACT_VERSION:
        errors.append(f"incompatible CONTRACT_VERSION: {api_ver} != {CONTRACT_VERSION}")
    for dict_attr in ("SKILL_CONFIGS", "RULE_CONFIGS"):
        val = getattr(mod, dict_attr, None)
        if val is not None and not isinstance(val, dict):
            errors.append(f"{dict_attr} must be dict")
    for fn_attr in ("get_extra_rule_files", "apply_upgrade_rules"):
        val = getattr(mod, fn_attr, None)
        if val is not None and not callable(val):
            errors.append(f"{fn_attr} must be callable")
    return errors


def validate_cli_plugin(mod: Any) -> List[str]:
    """校验 CLI 插件模块是否满足 agy_core.plugins 契约。"""
    errors: List[str] = []
    if not callable(getattr(mod, "register_subparsers", None)):
        errors.append("missing callable register_subparsers")
    if not callable(getattr(mod, "dispatch", None)):
        errors.append("missing callable dispatch")
    api_ver = getattr(mod, "CONTRACT_VERSION", CONTRACT_VERSION)
    if api_ver != CONTRACT_VERSION:
        errors.append(f"incompatible CONTRACT_VERSION: {api_ver} != {CONTRACT_VERSION}")
    return errors


def doctor_plugins() -> Dict[str, Any]:
    """核验所有已注册的 agy_core.templates / plugins / flyline_handlers 扩展点。"""
    report: Dict[str, Any] = {"ok": True, "contract_version": CONTRACT_VERSION, "groups": {}}
    for group in ("agy_core.templates", "agy_core.plugins", "agy_core.flyline_handlers"):
        entries = []
        for ep in entry_points(group=group):
            item: Dict[str, Any] = {"name": ep.name, "value": ep.value, "ok": True, "errors": []}
            try:
                loaded = ep.load()
                if group == "agy_core.templates":
                    errs = validate_template_plugin(loaded)
                    if errs:
                        item["ok"] = False
                        item["errors"] = errs
                        report["ok"] = False
                elif group == "agy_core.plugins":
                    errs = validate_cli_plugin(loaded)
                    if errs:
                        item["ok"] = False
                        item["errors"] = errs
                        report["ok"] = False
                elif group == "agy_core.flyline_handlers":
                    mapping = loaded() if callable(loaded) else loaded
                    if not isinstance(mapping, dict) or not all(callable(v) for v in mapping.values()):
                        item["ok"] = False
                        item["errors"] = ["flyline_handlers must return dict[str, callable]"]
                        report["ok"] = False
            except Exception as exc:
                item["ok"] = False
                item["errors"] = [str(exc)]
                report["ok"] = False
            entries.append(item)
        report["groups"][group] = entries
    return report
