"""
Atomic File System Operations & Windows Concurrency Guard
提供高并发安全、原子性替换与防 WinError 32 文件排他占用的文件写入工具
"""
import os
import sys
import json
import time
import uuid
import logging
from pathlib import Path
from typing import Any, Union, Optional

logger = logging.getLogger("agy_builder.atomic_fs")


def _is_transient_io_error(exc: OSError) -> bool:
    winerr = getattr(exc, "winerror", None)
    if os.name == "nt" and winerr in (5, 32, 33):
        return True
    return isinstance(exc, PermissionError)


def atomic_write_text(
    filepath: Union[str, Path],
    content: str,
    encoding: str = "utf-8",
    max_retries: int = 5,
    retry_delay: float = 0.05,
    newline: Optional[str] = "",
    allowed_root: Optional[Union[str, Path]] = None,
) -> Path:
    """原子写入文本文件（O_EXCL 独占临时文件 + fsync + 可选路径边界 + Windows 退避重试）。"""
    target = Path(filepath).resolve()
    if allowed_root is not None:
        root_resolved = Path(allowed_root).resolve()
        if not target.is_relative_to(root_resolved):
            raise ValueError(f"路径越界，目标不在允许根目录内: {target}")
    if target.is_dir():
        raise IsADirectoryError(f"目标路径是目录而非文件: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)

    attempts = max(1, int(max_retries))
    temp_name = f".tmp_{target.name}_{os.getpid()}_{uuid.uuid4().hex[:8]}"
    temp_path = target.parent / temp_name

    try:
        fd = os.open(str(temp_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding=encoding, newline=newline) as f:
            f.write(content)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError as e:
                logger.debug("底层设备不支持 fsync 落盘: %s", e)

        for attempt in range(attempts):
            try:
                os.replace(temp_path, target)
                return target
            except OSError as exc:
                if not _is_transient_io_error(exc) or attempt == attempts - 1:
                    logger.error("原子替换文件失败 [%s]: %s", target, exc)
                    raise
                time.sleep(retry_delay * (2 ** attempt))
        return target
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError as e:
                logger.debug("清理临时文件失败 [%s]: %s", temp_path, e)


def atomic_write_json(
    filepath: Union[str, Path],
    data: Any,
    indent: int = 2,
    ensure_ascii: bool = False,
    encoding: str = "utf-8",
    max_retries: int = 5
) -> Path:
    """原子写入 JSON 文件"""
    serialized = json.dumps(data, indent=indent, ensure_ascii=ensure_ascii)
    return atomic_write_text(
        filepath=filepath,
        content=serialized,
        encoding=encoding,
        max_retries=max_retries
    )


def safe_read_text(
    filepath: Union[str, Path],
    encoding: str = "utf-8",
    max_retries: int = 5,
    retry_delay: float = 0.05
) -> str:
    """带重试保护的安全文本读取，防范并发写入微秒级争用；文件不存在立即抛出。"""
    target = Path(filepath).resolve()
    attempts = max(1, int(max_retries))
    for attempt in range(attempts):
        try:
            return target.read_text(encoding=encoding)
        except FileNotFoundError:
            raise
        except OSError as exc:
            if not _is_transient_io_error(exc) or attempt == attempts - 1:
                raise
            time.sleep(retry_delay * (2 ** attempt))
    return ""


def safe_read_json(filepath: Union[str, Path], max_retries: int = 5) -> Any:
    """带重试保护的安全 JSON 读取"""
    content = safe_read_text(filepath, max_retries=max_retries)
    return json.loads(content)
