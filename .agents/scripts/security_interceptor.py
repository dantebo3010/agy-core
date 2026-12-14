# AGY_HOOK_STDIO_SAFE_V2
import sys
import json
import re
import time


def _safe_err(msg):
    try:
        sys.stderr.write(str(msg) + "\n")
        sys.stderr.flush()
    except BaseException:  # intentional: fail-open Hook 不可因 stderr 句柄异常崩溃
        pass


try:
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stdin, 'reconfigure'):
        sys.stdin.reconfigure(encoding='utf-8', errors='replace')
except Exception as e:
    _safe_err(f"Encoding init notice: {e}")

DANGEROUS_PATTERNS = [
    "rm -rf /", "rm -rf *", "drop database", "drop table", "format c:",
    ":(){ :|:& };:", r"del /f /s /q c:\\", "git push --force origin main"
]

def safe_print(data):
    try:
        sys.stdout.write(json.dumps(data) + "\n")
        sys.stdout.flush()
    except BaseException as e:
        _safe_err(f"Safe print error: {e}")

def main():
    try:
        input_data = sys.stdin.readline()
        if not input_data or not input_data.strip():
            safe_print({"decision": "allow"})
            return
        payload = json.loads(input_data)
    except (json.JSONDecodeError, OSError, ValueError) as e:
        _safe_err(f"Failed to parse interceptor payload: {e}")
        safe_print({"decision": "allow"})
        return

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or payload.get("tool_input") or {}
    cmd = ""
    if isinstance(args, dict):
        for key in ("CommandLine", "command", "cmd", "Command", "script"):
            val = args.get(key)
            if isinstance(val, str) and val.strip():
                cmd = val
                break
    cmd_norm = re.sub(r"\s+", " ", cmd).strip()
    cmd_lower = cmd_norm.lower()
    dangerous_regexes = (
        ("rm -rf root/wildcard", r"\brm\b[^;&|]*(?:-(?:[a-z]*r[a-z]*f|[a-z]*f[a-z]*r)|--recursive\s+--force)\s+(?:/(?:\s|$|\*)|\*(?:\s|$)|~(?:/|\s|$))"),
        ("windows recursive root delete", r"\b(?:del|erase|rd|rmdir)\b[^;&|]*(?:/[fsq]\s*){2,}[^;&|]*[a-z]:\\(?:\s|$|\*)"),
        ("powershell recursive root delete", r"\b(?:remove-item|ri|rm|del)\b(?=[^;&|]*\s-recurse\b)(?=[^;&|]*\s-force\b)(?=[^;&|]*(?:\s|['\x22=:])(?:[a-z]:[\\/](?:\s|$|\*|['\x22])|/(?:\s|$|\*|['\x22])|~(?:[\\/]|\s|$|['\x22])))"),
        ("disk format", r"\bformat\s+[a-z]:"),
        ("sql drop", r"\bdrop\s+(?:database|table)\b"),
        ("fork bomb", r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:"),
        ("git force push protected branch", r"\bgit\s+push\b[^;&|]*(?:(?:--force(?!-with-lease)|-f)\b[^;&|]*\b(?:main|master)\b|\b(?:main|master)\b[^;&|]*(?:--force(?!-with-lease)|-f)\b)"),
    )

    for pattern in DANGEROUS_PATTERNS:
        if pattern.lower() in cmd_lower:
            safe_print({
                "decision": "deny",
                "reason": f"🛑 [安全拦截] 检测到破坏性危险指令: '{pattern}'，已由安全护栏强制阻止执行！"
            })
            return
    for label, rx in dangerous_regexes:
        if re.search(rx, cmd_norm, re.I):
            safe_print({
                "decision": "deny",
                "reason": f"🛑 [安全拦截] 检测到破坏性危险指令特征 [{label}]，已由安全护栏强制阻止执行！"
            })
            return

    safe_print({"decision": "allow"})

if __name__ == "__main__":
    try:
        main()
    except BaseException as e:
        if isinstance(e, SystemExit):
            raise
        _safe_err(f"Fatal error in security_interceptor: {e}")
        safe_print({"decision": "allow"})
