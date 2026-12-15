# 📜 项目历史里程碑档案馆 (CHANGELOG.md)

## 🚀 v0.4.0 (2026-12-15)
- **子项目极薄壳运行时委托 (`runtime_manage.py`) 与模板漂移守卫**：新增 `runtime_manage.run_project_manager()` 支持子项目极薄壳 `manage.py` 动态委托至底座单一真理源；`embedded_manager.py` 新增 `sync_blank_template()` 与 `audit_project_drift()`，并由 `test_template_drift_guard.py` 强制守护空白模板零漂移。
- **底座写权硬隔离 (`global_hook_engine.py`)**：`PreToolUse` 新增四象限写隔离校验（`is_protected_substrate_path` / `is_mothership_workspace`），业务子工程会话禁止直接修改 `agy-core`、`AGY-OS`、`项目构建器` 及 `~/.gemini/config` 底座路径。
- **一键发布流水线 (`gatekeeper ship`)**：新增 `ship` 子命令串联 `audit-code` → `verify --mode quick --fast` → `hook-release` 三阶段 Fail-Fast 发布（支持 `--dry-run`）。
- **舰队模板漂移统一巡检 (`fleet-audit`)**：将 `template_drift` 与 `summary.template_drift_apps` 统一纳入 `audit_fleet_alignment()` 与 CLI `fleet-audit` 输出，并新增 `sync-blank-template` CLI 命令。
- **反虚伪静态门禁增强 (`anti_hypocrisy.py`)**：补强 AST 异常吞噬检测覆盖与回归单测，全量 665 项单测零违规满绿。

## 🚀 v0.3.0 (2026-12-10)
- **依赖反转与标准插件契约 (`entry_points`)**：移除公版 `generator.py` / `upgrader.py` 中的私有模板硬编码，统一通过 `agy_core.plugins` 与 `agy_core.templates` 标准契约动态加载。
- **四档上下文预算矩阵与 Hook 并发锁**：`context_budget.py` 落地 `200k`/`1m` × `heavy_coding`/`general_qa` 动态黄红线；`global_hook_engine.py` 新增跨进程文件锁合并去重（`_merge_and_save_budget_warn_state`）、缓存超时冷重启与长窗切模预警。
- **三档记忆路由与决策 TTL 淘汰**：`session_memory.py` 支持 `tail_only` / `structured_hot` / `deep_cold_recall` 自动分流与决策版本 TTL 淘汰（`pinned=True` 永久豁免）。
- **双槽位外脑分流与自身防护**：新增首轮/中途外脑分流提醒；`fleet_patrol.py` / `upgrader.py` 默认排除 `agy-core` 自身；`snapshot_manager.py` 动态解析运行态 `.pth` 路径。

## 📦 历史已达成里程碑归档

- [x] 0.2.0 P2-3 Dependency Inversion: Standalone `agy-core` substrate + external `entry_points` plugin injection
- [x] 0.1.0 Initial Open-Source Core Release: 5-stage fail-open lifecycle hook shim and global circuit breaker
- [x] Cross-platform file lock, atomic FS, and unified `SubstratePaths`
- [x] Snapshot & instant rollback engine
- [x] AST anti-hypocrisy linter, portability leak scanner, and `ForkScout`
