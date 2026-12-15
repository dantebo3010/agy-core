"""AGY-OS Thin-Stub Runtime Delegate for Project `manage.py`.

允许子项目使用 ~25 行极薄壳 `manage.py` 直接委托至底座单一真理源，
实现底座更新即全机即时生效，同时不破坏离线厚壳 `MANAGE_PY_TEMPLATE` 的零依赖自救能力。
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

from .embedded_manager import get_manage_py_content


def run_project_manager(base_dir: Path, argv: Optional[List[str]] = None) -> int:
    """在指定工程根目录下以受控命名空间运行底座标准 manage 逻辑。"""
    project_root = Path(base_dir).expanduser().resolve()
    virtual_file = str(project_root / "manage.py")
    source = get_manage_py_content()

    namespace = {
        "__name__": "__main__",
        "__file__": virtual_file,
        "__package__": None,
        "__builtins__": __builtins__,
    }

    old_argv = sys.argv
    try:
        if argv is not None:
            sys.argv = [virtual_file, *list(argv)]
        code = compile(source, virtual_file, "exec")
        exec(code, namespace)
        return 0
    except SystemExit as exc:
        code_val = exc.code
        if code_val is None:
            return 0
        if isinstance(code_val, int):
            return code_val
        return 1
    finally:
        sys.argv = old_argv
