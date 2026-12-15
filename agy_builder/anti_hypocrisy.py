"""
Antigravity 2.0 Anti-Hypocrisy & Silent Failure Linter (反虚伪与反异常吞噬扫描器)
基于 Python 原生 AST (抽象语法树) 静态分析，对工程代码中潜伏的静默异常吞噬 (except Exception: pass)
实施冷酷的物理拦截，杜绝“逻辑带着内伤装作健康”的纸面大厦现象。
"""
import ast
import os
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

class AntiHypocrisyLinter:
    """AST 静态反虚伪代码扫描器"""

    def scan_code_string(self, code_str: str, filename: str = "<memory>") -> List[Dict[str, Any]]:
        """扫描代码文本，精准捕获静默异常吞噬违规"""
        violations = []
        # 预处理：收集带 # noqa 豁免注释的行号
        noqa_lines: set = set()
        for lineno, line in enumerate(code_str.splitlines(), start=1):
            stripped = line.strip()
            if "# noqa" in stripped or "# COM cleanup" in stripped or "# intentional" in stripped:
                noqa_lines.add(lineno)

        try:
            tree = ast.parse(code_str, filename=filename)
        except SyntaxError as e:
            violations.append({
                "filename": filename,
                "line_number": e.lineno or 0,
                "violation_type": "SYNTAX_ERROR",
                "message": f"源码存在语法错误: {e.msg}",
                "severity": "CRITICAL"
            })
            return violations

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                # 检查 except 分支是否属于静默吞噬
                is_silent = False
                body = node.body

                # 场景 1: body 只有一个单独的 pass 语句
                if len(body) == 1 and isinstance(body[0], ast.Pass):
                    is_silent = True
                # 场景 2: body 仅包含空操作或简单常量字符串，没有任何 raise、logger、print、或返回
                elif all(isinstance(stmt, (ast.Pass, ast.Expr)) for stmt in body):
                    has_call = False
                    for stmt in body:
                        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                            has_call = True
                            break
                    if not has_call:
                        is_silent = True

                if is_silent:
                    # 检查行内豁免注释 (# noqa / # COM cleanup / # intentional)
                    if node.lineno in noqa_lines:
                        continue
                    except_name = "bare_except"
                    if node.type:
                        if isinstance(node.type, ast.Name):
                            except_name = node.type.id
                        elif isinstance(node.type, ast.Attribute):
                            except_name = node.type.attr

                    violations.append({
                        "filename": filename,
                        "line_number": node.lineno,
                        "violation_type": "SILENT_EXCEPTION_SWALLOW",
                        "except_type": except_name,
                        "message": f"在第 {node.lineno} 行发现静默异常吞噬 (except {except_name}: pass)，严禁掩盖物理错误！",
                        "severity": "HIGH"
                    })
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                if node.lineno in noqa_lines:
                    continue
                for item in node.items:
                    call = item.context_expr
                    if not isinstance(call, ast.Call):
                        continue
                    fn = call.func
                    is_lock = (isinstance(fn, ast.Name) and fn.id == "file_lock") or (
                        isinstance(fn, ast.Attribute) and fn.attr == "file_lock"
                    )
                    if not is_lock:
                        continue
                    var_name = item.optional_vars.id if isinstance(item.optional_vars, ast.Name) else None
                    checked = bool(var_name) and any(
                        isinstance(sub, ast.Name) and sub.id == var_name and isinstance(sub.ctx, ast.Load)
                        for stmt in node.body for sub in ast.walk(stmt)
                    )
                    if not checked:
                        reason = "未绑定 as <var>" if not var_name else f"绑定 {var_name} 但块内未校验"
                        violations.append({
                            "filename": filename,
                            "line_number": node.lineno,
                            "violation_type": "UNCHECKED_FILE_LOCK",
                            "except_type": "file_lock",
                            "message": f"在第 {node.lineno} 行发现未校验的 file_lock ({reason})，超时可能无锁裸奔！",
                            "severity": "HIGH"
                        })

        return violations

    def scan_file(self, filepath: Path) -> List[Dict[str, Any]]:
        """扫描单个 Python 源码文件"""
        p = Path(filepath).resolve()
        if not p.exists() or p.suffix != ".py":
            return []
        try:
            content = p.read_text(encoding="utf-8-sig", errors="replace")
            return self.scan_code_string(content, filename=str(p))
        except Exception as e:
            return [{
                "filename": str(p),
                "line_number": 0,
                "violation_type": "FILE_READ_ERROR",
                "message": f"读取文件失败: {str(e)}",
                "severity": "MEDIUM"
            }]

    def scan_directory(self, target_dir: Path, exclude_tests: bool = True) -> List[Dict[str, Any]]:
        """递归扫描目录下所有 Python 文件"""
        target = Path(target_dir).resolve()
        all_violations = []

        EXCLUDE_PARTS = {".git", ".venv", "venv", "__pycache__", ".snapshots", "node_modules", ".pytest_cache", "scratch"}
        if exclude_tests:
            EXCLUDE_PARTS.add("tests")

        for root, dirs, files in os.walk(target):
            # 排除非核心目录
            dirs[:] = [d for d in dirs if d not in EXCLUDE_PARTS]
            for fn in files:
                if fn.endswith(".py"):
                    fp = Path(root) / fn
                    res = self.scan_file(fp)
                    all_violations.extend(res)

        return all_violations
