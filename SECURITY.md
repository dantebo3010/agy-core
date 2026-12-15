# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `0.4.x` | :white_check_mark: |
| `0.3.x` | :warning: Critical fixes only |
| `< 0.3.0` | :x: |

## Security Model & Boundaries

AGY Core is a **100% local, zero-dependency** runtime guardrail substrate:
- **Zero Telemetry / Zero Outbound Network**: Core modules never transmit code, logs, or workspace metadata to external services.
- **Fail-Open Hook Isolation**: The lifecycle hook shim (`agy_hook_shim.py`) loads from versioned `runtime/releases/` snapshots and fails open on unexpected runtime errors so a bug in a hook script never bricks your IDE.
- **Substrate Write Isolation**: `PreToolUse` enforces workspace boundary checks preventing untrusted child-project sessions from modifying core substrate code or global configuration directories.
- **Untrusted Input Boundary**: External repositories, forks, diffs, and PRs inspected via `fork-inspect` are treated strictly as untrusted data.

## Reporting a Vulnerability

If you discover a security vulnerability (e.g., hook bypass, path traversal in snapshot/write-isolation checks, or unintended leakage in `opensource_sync`):

1. **Please do not open a public Issue** with exploit details.
2. Use GitHub **Private Vulnerability Reporting** (Security Advisories) on `mistriver-lab/agy-core`, or contact the maintainers directly via GitHub.
3. Include a minimal reproduction script or test case, affected version, and OS/Python version.

We aim to acknowledge reports within **72 hours** and provide a fix or mitigation guidance promptly.
