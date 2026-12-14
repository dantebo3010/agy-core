"""
AGY-OS 跨进程轻量文件锁基座 (纯 Python 标准库, Windows + POSIX 兼容).

设计目标:
1. 内核级排他锁: 基于持久化 .lock 文件句柄 + OS 非阻塞排他锁 (Windows msvcrt.locking / POSIX fcntl.flock)，
   进程崩溃或强杀时由 OS 内核自动释放锁，彻底消除 O_EXCL 写 metadata 窗口与 PID 复用误删活锁问题；
2. 诊断元数据: 持锁后尽力覆写 pid/token/created_at 供排查，但不依赖 unlink 释放锁 (Windows 下避免 WinError 32)；
3. 双模互斥:
   - blocking=True: 带抖动退避等待，保护 read-modify-write 共享状态合并；
   - blocking=False: Single-Flight 非阻塞试锁，防重型 Hook/快照多实例叠罗汉；
4. Fail-Open 释放: 解锁并关闭句柄，清理异常绝不外溢。
"""
from __future__ import annotations

import errno
import json
import os
import random
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterator, Optional, Tuple, Union

_THREAD_LOCKS = threading.local()

if os.name == "nt":
    import msvcrt
else:
    import fcntl

_STILL_ACTIVE = 259
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_ERROR_ACCESS_DENIED = 5


def is_pid_alive(pid: int) -> bool:
    """判断指定 PID 进程是否仍在运行；不确定时安全返回 True 避免误删活锁。"""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if pid == os.getpid():
        return True

    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel32.OpenProcess.restype = wintypes.HANDLE
            kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
            kernel32.GetExitCodeProcess.restype = wintypes.BOOL
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL

            handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not handle:
                err = ctypes.get_last_error()
                return err == _ERROR_ACCESS_DENIED
            try:
                exit_code = wintypes.DWORD()
                if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return int(exit_code.value) == _STILL_ACTIVE
                return True
            finally:
                kernel32.CloseHandle(handle)
        except Exception:  # intentional: 探测系统 API 异常时保守视为存活
            return True

    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _is_lock_busy_error(exc: OSError) -> bool:
    winerr = getattr(exc, "winerror", None)
    if os.name == "nt" and winerr in (5, 32, 33):
        return True
    return isinstance(exc, PermissionError) or exc.errno in (
        errno.EACCES,
        errno.EAGAIN,
        errno.EDEADLK,
        getattr(errno, "EWOULDBLOCK", errno.EAGAIN),
    )


def _acquire_os_lock(lock_path: Path, token: str) -> Tuple[Optional[int], bool]:
    """打开持久化锁文件并尝试获取 OS 非阻塞排他锁；返回 (fd, retryable)。"""
    fd: Optional[int] = None
    locked = False
    try:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        locked = True

        try:
            payload = json.dumps(
                {"pid": os.getpid(), "token": token, "created_at": time.time()},
                ensure_ascii=False,
            ).encode("utf-8")
            os.lseek(fd, 0, os.SEEK_SET)
            os.write(fd, payload)
            os.ftruncate(fd, len(payload))
        except OSError:  # intentional: 诊断元数据写入属尽力而为，不影响排他锁持有
            pass
        return fd, False
    except OSError as exc:
        if locked:
            _release_os_lock(fd)
        elif fd is not None:
            try:
                os.close(fd)
            except OSError:  # intentional: best-effort fd cleanup on failed acquire
                pass
        return None, _is_lock_busy_error(exc)
    except BaseException:
        if locked:
            _release_os_lock(fd)
        elif fd is not None:
            try:
                os.close(fd)
            except OSError:  # intentional: best-effort fd cleanup on interrupt
                pass
        raise


def _release_os_lock(fd: Optional[int]) -> None:
    """释放 OS 排他锁并关闭文件句柄，异常绝不外溢。"""
    if fd is None:
        return
    try:
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:  # intentional: Fail-Open 释放锁异常绝不外溢
        pass
    finally:
        try:
            os.close(fd)
        except OSError:  # intentional: best-effort fd close
            pass


@contextmanager
def file_lock(
    lock_path: Union[Path, str],
    *,
    blocking: bool = True,
    timeout: float = 1.5,
    stale_seconds: float = 30.0,
    poll_interval: float = 0.02,
    reentrant: bool = False,
) -> Iterator[bool]:
    """
    跨进程文件锁上下文管理器 (签名保持向后兼容，stale_seconds 保留参数位)。

    - blocking=True: 在 timeout 秒内带抖动退避抢锁，yield True/False。
    - blocking=False: 仅非阻塞试抢一次，yield True/False。
    """
    del stale_seconds  # 内核级锁在持锁进程死亡时由 OS 自动释放，无需按 mtime 强删
    path = Path(lock_path).resolve()
    lock_key = str(path).lower() if os.name == "nt" else str(path)
    held: Dict[str, int] = getattr(_THREAD_LOCKS, "held", None)
    if held is None:
        held = {}
        _THREAD_LOCKS.held = held

    if reentrant and held.get(lock_key, 0) > 0:
        held[lock_key] += 1
        try:
            yield True
        finally:
            held[lock_key] -= 1
            if held[lock_key] <= 0:
                held.pop(lock_key, None)
        return

    token = uuid.uuid4().hex
    lock_fd: Optional[int] = None

    try:
        lock_fd, retryable = _acquire_os_lock(path, token)
        if lock_fd is None and retryable and blocking and timeout > 0:
            deadline = time.monotonic() + float(timeout)
            base_sleep = max(0.005, float(poll_interval))
            while time.monotonic() < deadline:
                sleep_s = min(base_sleep * (0.5 + random.random()), max(0.001, deadline - time.monotonic()))
                time.sleep(sleep_s)
                lock_fd, retryable = _acquire_os_lock(path, token)
                if lock_fd is not None or not retryable:
                    break

        if lock_fd is not None:
            held[lock_key] = 1
        yield lock_fd is not None
    finally:
        if lock_fd is not None:
            held.pop(lock_key, None)
            _release_os_lock(lock_fd)
