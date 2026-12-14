# -*- coding: utf-8 -*-
"""
Flyline Reactor (飞线自动反应堆)
负责带电自驱动地从飞地总线主动发现、消费滞留信件与死信，
执行针对业务工程的零侵入配置与规则装配（支持通过 agy_core.flyline_handlers 扩展点注入），
并生成物理 ACK 确认回执与自动归档闭环。
"""

import os
import json
import time
import uuid
import logging
from importlib.metadata import entry_points
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable

from agy_builder.substrate_paths import SubstratePaths
from agy_builder.atomic_fs import atomic_write_json
from agy_builder.flyline_organizer import FlylineOrganizer

logger = logging.getLogger("agy_builder.flyline_reactor")


class FlylineReactor:
    """飞线自动反应堆执行引擎"""

    def __init__(
        self,
        bus_dir: Optional[Union[str, Path]] = None,
        default_target_path: Optional[Union[str, Path]] = None
    ):
        self.organizer = FlylineOrganizer(bus_dir=bus_dir)
        self.bus_dir = self.organizer.bus_dir
        self.archive_dir = self.organizer.archive_dir
        self.default_target_path = Path(default_target_path).resolve() if default_target_path else None
        self._handlers: Dict[str, Callable[[Dict[str, Any], Path], Any]] = {}
        self._load_plugin_handlers()

    def _load_plugin_handlers(self) -> None:
        """从 agy_core.flyline_handlers 扩展点动态加载外部或私有业务处理器。"""
        try:
            eps = entry_points(group="agy_core.flyline_handlers")
        except Exception as exc:
            logger.debug("读取 flyline_handlers 扩展点失败: %s", exc)
            return
        for ep in eps:
            try:
                factory = ep.load()
                mapping = factory() if callable(factory) else factory
                if isinstance(mapping, dict):
                    for k, fn in mapping.items():
                        if callable(fn):
                            self._handlers.setdefault(str(k), fn)
            except Exception as exc:
                logger.warning("加载 flyline_handlers 扩展点 [%s] 失败: %s", ep.name, exc)

    def register_handler(self, intent: str, handler: Callable[[Dict[str, Any], Path], Any]) -> None:
        """注册针对特定 Intent 的自定义装配处理器"""
        self._handlers[intent] = handler

    def produce_ack(
        self,
        intent_artifact: Union[Path, str, Dict[str, Any]],
        status: str = "SUCCESS",
        details: Optional[Dict[str, Any]] = None
    ) -> Path:
        """在总线上生成并持久化物理 ACK 确认回执文件"""
        if isinstance(intent_artifact, (Path, str)):
            p = Path(intent_artifact)
            original_file = p.name
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        else:
            data = intent_artifact or {}
            original_file = data.get("filename", "memory_payload.json")

        intent_name = data.get("intent", "UNKNOWN_INTENT")
        target_name = data.get("target") or data.get("payload", {}).get("target_app", "unknown_target")

        nonce = uuid.uuid4().hex[:6]
        ts_ms = int(time.time() * 1000)
        safe_intent = intent_name.replace(".", "_").replace("/", "_")
        ack_filename = f"ack_{ts_ms}_{nonce}_{safe_intent}.json"
        ack_path = self.bus_dir / ack_filename

        ack_data = {
            "ack_id": f"ack_{ts_ms}_{nonce}",
            "intent": f"ACK_{intent_name}",
            "original_intent": intent_name,
            "original_file": original_file,
            "target_app": target_name,
            "status": status,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "details": details or {}
        }

        atomic_write_json(ack_path, ack_data)
        logger.info("已生成 ACK 确认回执: %s", ack_filename)
        return ack_path

    def _resolve_target(
        self,
        target_project_path: Optional[Union[str, Path]] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> Optional[Path]:
        """确定性解析目标工程物理路径，绝不盲猜"""
        if target_project_path:
            p = Path(target_project_path).resolve()
            if p.exists():
                return p

        payload = data.get("payload", {}) if isinstance(data, dict) else {}
        target_path_cand = payload.get("target_path") or (data.get("target_path") if isinstance(data, dict) else None)
        if target_path_cand:
            p = Path(target_path_cand).resolve()
            if p.exists():
                return p

        app_name = payload.get("target_app") or (data.get("target") if isinstance(data, dict) else None)
        if app_name:
            resolved = SubstratePaths().resolve_app(app_name)
            if resolved and resolved.exists():
                return resolved

        # 支持根据 caller 回溯宿主工程
        caller_name = data.get("caller") if isinstance(data, dict) else None
        if caller_name:
            resolved = SubstratePaths().resolve_app(caller_name)
            if resolved and resolved.exists():
                return resolved
            if caller_name in ("项目构建器", "builder") and Path.cwd().exists():
                return Path.cwd()

        if self.default_target_path and self.default_target_path.exists():
            return self.default_target_path

        # 尝试使用 target_path_cand 创建目录（若作为新路径注入）
        if target_path_cand:
            p = Path(target_path_cand).resolve()
            p.mkdir(parents=True, exist_ok=True)
            return p

        return None

    def react_intent(
        self,
        intent_file_or_data: Union[Path, str, Dict[str, Any]],
        target_project_path: Optional[Union[str, Path]] = None,
        auto_archive: bool = True
    ) -> Dict[str, Any]:
        """
        核心装配反应堆：消费单一意图并对目标工程实施零代码污染装配，
        随后产生物理 ACK 并安全归档原工件。
        """
        source_file: Optional[Path] = None
        if isinstance(intent_file_or_data, (Path, str)):
            source_file = Path(intent_file_or_data).resolve()
            if not source_file.exists():
                return {
                    "status": "FAILED",
                    "error": f"意图文件不存在: {source_file}",
                    "ack_file": None
                }
            try:
                data = json.loads(source_file.read_text(encoding="utf-8"))
            except Exception as e:
                return {
                    "status": "FAILED",
                    "error": f"读取意图文件失败: {e}",
                    "ack_file": None
                }
        else:
            data = intent_file_or_data

        intent = str(data.get("intent") or data.get("contract") or data.get("channel") or "").strip()
        payload = data.get("payload", {}) if isinstance(data.get("payload"), dict) else {}
        target_path = self._resolve_target(target_project_path, data)

        if not target_path or not target_path.exists():
            return {
                "status": "FAILED",
                "error": f"无法确定有效的目标工程物理路径: {target_project_path or data.get('target')}",
                "intent": intent,
                "ack_file": None
            }

        affected_files: List[Path] = []
        details: Dict[str, Any] = {}

        try:
            # 1. 优先调用自定义注册 Handler / 扩展点注入 Handler
            if intent in self._handlers:
                res = self._handlers[intent](data, target_path)
                if isinstance(res, dict) and ("affected_files" in res or "details" in res):
                    for f in res.get("affected_files") or []:
                        affected_files.append(Path(f))
                    if isinstance(res.get("details"), dict):
                        details.update(res["details"])
                else:
                    details["custom_handler_result"] = res

            elif intent == "os.feedback.gap":
                gap_id = payload.get("gap_id") or "GAP_UNKNOWN"
                gap_log = target_path / ".agents" / "gaps.json"
                gap_log.parent.mkdir(parents=True, exist_ok=True)
                gaps = []
                if gap_log.exists():
                    try:
                        gaps = json.loads(gap_log.read_text(encoding="utf-8"))
                    except Exception:
                        gaps = []
                # 去重：按 gap_id + timestamp + title 组合，避免重复写入同一条 GAP
                def _gap_fingerprint(entry):
                    p = entry.get("payload", {})
                    return (
                        p.get("gap_id", ""),
                        entry.get("timestamp", ""),
                        p.get("title", ""),
                    )
                existing_fps = {_gap_fingerprint(g) for g in gaps}
                new_fp = _gap_fingerprint(data)
                if new_fp not in existing_fps:
                    gaps.append(data)
                    gap_log.write_text(json.dumps(gaps, ensure_ascii=False, indent=2), encoding="utf-8")
                    details["gap_recorded"] = gap_id
                    affected_files.append(gap_log)
                else:
                    details["gap_skipped_duplicate"] = gap_id

            else:
                # 仅显式声明 auto_apply_files=True 的通用意图允许落盘，禁止静默吞噬未知业务意图
                if payload.get("auto_apply_files") is True and isinstance(payload.get("files"), dict):
                    for rel_p, content in payload["files"].items():
                        dest = (target_path / rel_p).resolve()
                        if not dest.is_relative_to(target_path.resolve()):
                            raise ValueError(f"拒绝越界写入路径: {rel_p}")
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_text(str(content), encoding="utf-8")
                        affected_files.append(dest)
                    details["note"] = f"通用意图 {intent} 装配完成"
                else:
                    return {
                        "status": "SKIPPED_NO_HANDLER",
                        "intent": intent,
                        "target": str(target_path),
                        "ack_file": None,
                        "archived_file": None,
                        "affected_files": [],
                        "details": {"reason": f"未注册处理器，保留原工件防误伤: {intent}"}
                    }

            # 写入物理 ACK 回执
            details["affected_files"] = [str(f) for f in affected_files]
            ack_file = self.produce_ack(data, status="SUCCESS", details=details)

            # 归档原意图文件
            archived_file = None
            if auto_archive and source_file and source_file.exists():
                archived_file = self.organizer.archive_file(source_file)

            return {
                "status": "SUCCESS",
                "intent": intent,
                "target": str(target_path),
                "ack_file": str(ack_file),
                "archived_file": str(archived_file) if archived_file else None,
                "affected_files": [str(f) for f in affected_files],
                "details": details
            }

        except Exception as e:
            logger.error("反应堆消费意图 [%s] 异常: %s", intent, e, exc_info=True)
            ack_file = self.produce_ack(data, status="FAILED", details={"error": str(e)})
            return {
                "status": "FAILED",
                "intent": intent,
                "target": str(target_path),
                "error": str(e),
                "ack_file": str(ack_file)
            }

    def consume_all_pending(
        self,
        target_project_path: Optional[Union[str, Path]] = None,
        include_dead_letters: bool = True
    ) -> Dict[str, Any]:
        """
        扫描总线中所有待处理的活跃意图与超期死信，一键自动批量装配至目标工程，
        生成全套 ACK 回执并将原信件送入归档目录。
        """
        audit = self.organizer.audit_bus()
        candidates = list(audit["active_intents"])
        if include_dead_letters:
            candidates.extend(audit["dead_letters"])

        results: List[Dict[str, Any]] = []
        success_count = 0
        failed_count = 0

        for item in candidates:
            p = Path(item["path"])
            if not p.exists():
                continue

            res = self.react_intent(p, target_project_path=target_project_path)
            results.append(res)
            if res.get("status") == "SUCCESS":
                success_count += 1
            else:
                failed_count += 1

        return {
            "scanned_count": len(candidates),
            "processed_count": len(results),
            "success_count": success_count,
            "failed_count": failed_count,
            "results": results
        }
