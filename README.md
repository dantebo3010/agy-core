<div align="center">

# AGY Core

**Put a physical safety belt on your AI coding agents.**  
**给 AI 编程助手装上一套看得见、拦得住的“物理级安全带”。**

[![AGY Core CI](https://github.com/mistriver-lab/agy-core/actions/workflows/ci.yml/badge.svg)](https://github.com/mistriver-lab/agy-core/actions/workflows/ci.yml)
![Release](https://img.shields.io/badge/release-v0.4.0-blue.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![Tests](https://img.shields.io/badge/tests-665%20passed-brightgreen.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen.svg)

[中文说明](#中文说明) · [English](#english) · [变更日志 (Changelog)](CHANGELOG.md) · [架构规范 (Specs)](docs/specs/README.md) · [安全策略 (Security)](SECURITY.md)

<br/>

![AGY Core Terminal Demo](assets/demo_terminal.svg)

</div>

---

<a id="中文说明"></a>

## 中文说明

### 你是不是也遇到过这些 AI 写代码的抓狂瞬间？

用 AI 写几十行小脚本很爽，但一旦拿它写大项目、跑长会话，很快就会遇到 4 个让人血压飙升的坑：

1. **改着改着把原本能跑的代码改崩了**，你想退回 5 分钟前的状态，发现它没帮你做快照；
2. **报错被它偷偷吞了**：AI 为了让你看到“运行成功”，随手写了一句 `except Exception: pass` 把错误掩盖掉，逻辑其实带着内伤；
3. **聊到后面突然失忆/爆窗**：上下文越来越长，Token 飞速燃烧，AI 开始重复犯你刚才纠正过的错误；
4. **口头假装“测试全通过”**：实际根本没跑真机测试，或者挑了个无关脚本跑一下就交差。

**AGY Core 就是从这些真实踩坑里长出来的。**  
它不靠“求求 AI 遵守提示词”，而是用**纯 Python 标准库（零三方强依赖）**写成了一套硬核运行时底座：把快照备份、异常扫描、Hook 拦截、Token 熔断、跨会话记忆和 Fork 魔改侦察全部变成确定性的代码门禁。

> **适合谁？** 如果你只是偶尔让 AI 写个几十行一次性脚本，你可能用不上它；但只要你开始用 AI 长期维护真实工程、开多窗口并发跑几十上百步长会话，它就是你的**黑匣子与安全带**。

---

### 有没有 AGY Core，差别在哪？

| 常见翻车现场 | 没有护栏（纯靠 Prompt） | 装上 AGY Core 之后 |
| :--- | :--- | :--- |
| **AI 偷偷吞异常** | 写了 `except: pass`，程序带着内伤假装正常 | `audit-code` 用 AST 静态扫描直接揪出具体行号并阻断 |
| **大改把工程改崩** | 只能翻聊天记录手动还原，或者祈祷上次 commit 了 | 每次动作前 `SnapshotManager` 自动打原子快照，随时秒级回退 |
| **长会话失忆 / 爆 Token** | 聊到 150 步开始胡言乱语、反复烧额度 | `STATE.md` 断点续存 + `Token/Step` 黄红线预警与硬熔断 |
| **Hook 改挂了弄崩 IDE** | 改坏一行 Hook 脚本，整个客户端工具调用直接瘫痪 | `agy_hook_shim.py` 从受控 `releases/` 快照加载，异常自动 Fail-Open 放行 |
| **合并别人 Fork 魔改** | 面对几千行 Diff 两眼一抹黑，怕带进对方私有路径 | `fork-inspect` 自动出 AST 符号增删报告 + 揪出硬编码用户路径 |

---

### 30 秒直接上手体验（不需要任何特定 IDE）

哪怕你不用 Antigravity 客户端，只要电脑上有 Python（3.9+），**现在就能拿你手头任意一个现有项目试跑**：

```bash
# 1. 一行安装（零运行时三方依赖，不污染你现有项目的包环境）
pip install git+https://github.com/mistriver-lab/agy-core.git

# 2. 进入你的任意项目目录，跑一键新手向导
cd your-project
agy-gatekeeper setup --dir .
```

跑完之后，你会立刻看到类似这样的体检报告（自动建好安全快照 + 顺手扫出隐藏 Bug）：

```text
================================================================
🚀 AGY Core Onboarding & Setup Summary
================================================================
Target Workspace : /path/to/your-project
Python / Git     : Python 3.11.9 | git=OK
Detected Clients : antigravity
Actions Taken    : create:STATE.md, create:.agents/rules/GEMINI.md, create:baseline_snapshot
Code Health Scan : 2 issues (2 silent except:pass)
Global Hooks     : skipped
----------------------------------------------------------------
Next Steps (下一步建议):
  1. Run `agy-gatekeeper audit-code` anytime to catch hidden silent exceptions.
  2. Run `agy-gatekeeper fork-inspect main <branch>` to inspect forks safely.
================================================================
```

想单独查静默异常、或者给代码打个安全备份？直接跑：

```bash
agy-gatekeeper audit-code          # 扫描项目里隐藏的 except: pass
agy-gatekeeper fork-inspect main fork_remote/main   # 看懂别人 Fork 分支改了啥
```

---

### 实战前后对比效果（一眼看懂值不值）

#### 场景 1：AI 偷偷写了 `except: pass` 掩盖报错
- **没有 AGY Core（Before）**：测试脚本“看似没报错”，你以为修好了，上线后静默丢数据。
- **装上 AGY Core（After）**：运行 `agy-gatekeeper audit-code`，毫秒级精准定位到行号并阻断提交：
```text
🛡️ 正在执行反虚伪与静默异常吞噬 AST 静态扫描: ./your-project ...
============================================================
📋 代码反虚伪体检报告 (发现 1 处潜伏违规)
============================================================
🔴 src/sync_worker.py:42 -> 发现静默异常吞噬 (except Exception: pass)，严禁掩盖物理错误！
```

#### 场景 2：AI 连续 4 次重复报错死循环 / 试图整读 5,000 行大文件爆窗
- **没有 AGY Core（Before）**：主线程一路空转烧完几万 Token，或者上下文直接爆炸失忆。
- **装上 AGY Core（After）**：`PreToolUse` Hook 当场物理返回 `deny` 拦截并给出替代路线：
```json
{
  "decision": "deny",
  "reason": "检测到连续 4 次同类工具调用失败，触发防死循环熔断，请先定位根因或切换策略。"
}
```

#### 场景 3：想借鉴别人 GitHub Fork 里的好功能，但 Diff 有上千行
- **没有 AGY Core（Before）**：翻几千行 Diff 眼花缭乱，一不小心把对方的 `C:\Users\<user>` 硬编码一起合进来。
- **装上 AGY Core（After）**：跑一句 `agy-gatekeeper fork-inspect main fork_remote/main`，直接看懂：
```text
# Fork 魔改侦察报告 (main ... fork_remote/main)
- 变更文件总数: 2
- 分类分布: {'hook_or_gate': 1, 'tests': 1}
- ⚠️ 检测到硬编码用户路径（建议重写提取而非直接 cherry-pick）: ['agy_builder/hook_rules.py']

## 变更明细
- [M] agy_builder/hook_rules.py (hook_or_gate) | +符号: BaseRule.fast_guard, new_helper | ⚠️硬编码用户: dev_mod
- [A] tests/test_fast_guard.py (tests) | +符号: test_fast_guard
```

---

### ✨ What's New in v0.4.0（核心能力更新）

- **子项目极薄壳委托 (`runtime_manage.py`) 与模板漂移守卫**：新增 [runtime_manage.py](agy_builder/runtime_manage.py) 支持业务工程使用极薄壳 `manage.py` 动态委托至底座单一真理源；[embedded_manager.py](agy_builder/embedded_manager.py) 新增 `sync_blank_template()` 与 `audit_project_drift()`，保障派生模板零漂移。
- **底座写权硬隔离 (`global_hook_engine.py`)**：`PreToolUse` 新增四象限写隔离保护（`is_protected_substrate_path` / `is_mothership_workspace`），防止业务子工程会话越权篡改底座源码与全局配置。
- **三阶段一键发布 (`gatekeeper ship`)**：串联 `audit-code` → `verify --mode quick --fast` → `hook-release` Fail-Fast 发布流水线（支持 `--dry-run` 预演）。
- **舰队模板漂移统一巡检 (`fleet-audit`)**：将 `template_drift` 与 `summary.template_drift_apps` 统一纳入 `audit_fleet_alignment()` 与 CLI 输出，新增 `sync-blank-template` 子命令。
- **历史版本**：`v0.3.0`（`entry_points` 插件反转、四档上下文预算矩阵、三档记忆路由与 TTL 淘汰）及更早变更详见 [CHANGELOG.md](CHANGELOG.md)。

---

### 🏛️ 分层架构与插件拓扑

```mermaid
flowchart TB
    subgraph Apps["业务子工程（零代码入侵 / 可选极薄壳 manage.py）"]
        A1["App A (Python / Web)"]
        A2["App B (Data / AI)"]
    end

    subgraph Core["agy-core（MIT 公版单一真理源 · 零三方依赖）"]
        G["Gatekeeper CLI & 门禁<br/>setup / audit-code / verify / ship / fleet-audit"]
        H["5-Stage Fail-Open Hooks<br/>写权硬隔离 · Token 熔断 · 防死循环"]
        R["Runtime 基础设施<br/>file_lock · atomic_fs · snapshots · memory"]
    end

    subgraph Plugins["外部私有/社区扩展（PEP 621 entry_points 动态注入）"]
        P1["agy_core.plugins<br/>自定义 CLI 子命令"]
        P2["agy_core.templates<br/>垂直领域工程模板"]
    end

    A1 & A2 -->|thin-stub / CLI| Core
    Plugins -->|importlib.metadata| Core
```

---

### ⌨️ 常用 CLI 命令速查

| 命令 | 作用 | 典型场景 |
| :--- | :--- | :--- |
| `agy-gatekeeper setup --dir .` | 一键初始化护栏、基线快照与首轮体检 | 新项目或存量项目首次接入 |
| `agy-gatekeeper audit-code` | AST 静态扫描静默异常吞噬 (`except: pass`) | 提交前防 AI 偷偷吞报错 |
| `agy-gatekeeper verify --if-changed` | 按变更影响面真机跑回归测试 | 改码后验收，拒绝口头假满绿 |
| `agy-gatekeeper ship [--dry-run]` | 串联 `audit-code → verify → hook-release` | 底座改动后一键安全发布 |
| `agy-gatekeeper hook-release / hook-rollback` | 原子发布或 1 秒回退全局 Hook 运行态 | 升级/回滚客户端 Hook 护栏 |
| `agy-gatekeeper fleet-audit --json` | 只读巡检多工程对齐度、venv 与模板漂移 | 同时维护多个 AI 工程时体检 |
| `agy-gatekeeper fork-inspect main <branch>` | AST 符号级 Fork 差异报告 + 硬编码路径排查 | 安全吸收社区 Fork 魔改 |
| `agy-gatekeeper memory search <关键词>` | 检索跨会话决策与踩坑冷库 | 新开窗口快速找回历史上下文 |

---

### 6 大核心精髓（打开源码看门道）

仓库里包含 **665 项跨平台自动化测试**，全部精髓浓缩在下面 6 块能力里：

#### 1. 5 阶段 Fail-Open 生命周期钩子（不怕改坏弄崩客户端）
```mermaid
flowchart LR
    S["SessionStart<br/>自动恢复 STATE.md 与基线"] --> PI["PreInvocation<br/>选模校准与预算检查"]
    PI --> PT["PreToolUse<br/>高危命令/大文件读图拦截"]
    PT --> PO["PostInvocation<br/>轨迹审计与跨窗记忆同步"]
    PO --> ST["Stop<br/>变更回归验证与状态瘦身"]
```
- 核心入口：[global_hook_engine.py](agy_builder/global_hook_engine.py) 与零依赖垫片 [agy_hook_shim.py](agy_builder/agy_hook_shim.py)
- 亮点：运行期从 `~/.gemini/antigravity/runtime/releases/<current.txt>` 加载受控快照，**你平时在开发目录改代码，绝对不会把正在使用的 IDE 窗口搞瘫痪**；万一垫片遇到极端异常，自动记录日志并 Fail-Open 放行。

#### 2. 反虚伪代码审计与智能分层测试（拒绝“假满绿”）
- 核心模块：[anti_hypocrisy.py](agy_builder/anti_hypocrisy.py)、[gatekeeper.py](agy_builder/gatekeeper.py)、[test_impact_analyzer.py](agy_builder/test_impact_analyzer.py)
- 亮点：基于 Python AST 静态抓出静默异常吞噬；改代码后结合影响面分析（TTIA）精准挑选受波及测试套件真机运行，生成带耗时与真实通过数的防伪结果。

#### 3. 跨进程文件锁与秒级原子快照（多窗口并发不打架）
- 核心模块：[file_lock.py](agy_builder/file_lock.py)、[atomic_fs.py](agy_builder/atomic_fs.py)、[snapshot_manager.py](agy_builder/snapshot_manager.py)
- 亮点：纯标准库实现的 Windows + POSIX 跨进程文件锁（带 PID 存活探测与 Token 校验），支持多窗口同时工作而不写花共享状态；重大操作前秒级打快照，支持一键原子回退。

#### 4. `STATE.md` 跨会话记忆与 Token 防爆守卫
- 核心模块：[state_manager.py](agy_builder/state_manager.py)、[session_memory.py](agy_builder/session_memory.py)、[context_budget.py](agy_builder/context_budget.py)、[token_patrol.py](agy_builder/token_patrol.py)
- 亮点：只统计活跃上下文窗口的真实水位，防死循环、防连续无意义重试、防直接整读超大文档/多图爆窗；新开对话窗口自动注入上个窗口的焦点、决策与踩坑约束。

#### 5. 选模校准与智能体轨迹评测
- 核心模块：[model_calibration_gate.py](agy_builder/model_calibration_gate.py)、[harness_router.py](agy_builder/harness_router.py)、[trajectory_evaluator.py](agy_builder/trajectory_evaluator.py)
- 亮点：根据任务复杂度（改错别字 vs 底层并发重构）做轻量模型档位提醒，并支持对智能体工具调用轨迹做偏序 DAG 与黄金用例断言。

#### 6. Fork 魔改侦察与公版脱敏同步（为社区共建而生）
- 核心模块：[fork_scout.py](agy_builder/fork_scout.py)、[opensource_sync.py](agy_builder/opensource_sync.py)
- 亮点：别人 Fork 魔改了你的项目？用 `fork-inspect` 一键生成 AST 符号级变更摘要 + 硬编码隐私路径检测，还能用 `git worktree` 在沙箱里零污染试跑，好功能直接无损提取合入。

---

### 给开发者与魔改者的地图

```text
agy-core/
├── agy/                  # 顶层统一系统 API（一行 import agy）
├── agy_builder/          # 全部核心引擎（Hook、门禁、锁、快照、ForkScout、向导）
├── scripts/              # Git Hooks 与独立守护/审计脚本
├── .agents/              # 精简规则、子代理配置与默认 hooks.json
├── tests/                # 665 项跨平台自动化单测（Ubuntu + Windows CI 全绿）
├── docs/specs/           # 架构设计与安全护栏技术规范集
├── CHANGELOG.md          # 版本演进与里程碑变更日志
├── SECURITY.md           # 安全模型与漏洞反馈策略
├── pyproject.toml        # PEP 621 标准打包配置
├── CONTRIBUTING.md       # 贡献与模块化扩展指南
└── LICENSE               # MIT License
```

- **本地开发安装**：
  ```bash
  git clone https://github.com/mistriver-lab/agy-core.git
  cd agy-core
  pip install -e ".[dev]"
  pytest -m "not slow and not real_bus" -q
  ```
- **接入全局 Hook 与原子发布（`hook-release`）**：
  ```bash
  python -m agy_builder.gatekeeper setup --install-hooks   # 自动备份原有 hooks.json 为 .bak
  python -m agy_builder.gatekeeper hook-release            # 全量 py_compile + 导入冒烟 + Hook 单测门禁，通过后原子发布至 runtime/releases/
  python -m agy_builder.gatekeeper hook-status             # 检查全局 hooks.json 挂载与配置漂移状态
  ```
  `hook-release` 会在跨进程锁（`.release.lock`）保护下先校验编译、子进程导入与 6 组 Hook 门禁测试，全部通过后才原子切换 `runtime/releases/current.txt` 并同步垫片，任一环节失败均自动中止且不污染线上运行态。
- **扩展外部插件与模板（PEP 621 `entry_points` 注入）**：
  在外部插件包的 `pyproject.toml` 中声明入口点并 `pip install -e .`，AGY Core 即可自动发现加载：
  ```toml
  [project.entry-points."agy_core.plugins"]
  my_cli = "my_pkg.cli_plugin"          # 模块需暴露 register_subparsers(subparsers) 与 dispatch(action, args, gk, ...)

  [project.entry-points."agy_core.templates"]
  my-template = "my_pkg.template_mod"   # 按 template_id 动态加载，与 agy-core 零源码耦合
  ```
- **被 Hook 拦住了怎么办？（安全逃生口）**：
  - 如果是 Hook 升级后误拦：执行 `python -m agy_builder.gatekeeper hook-rollback` 一秒回退到上一版稳定快照；
  - 想排查为什么被拦或看垫片异常日志：直接查看 `~/.gemini/antigravity/logs/hook_failures.log`；
  - 本地临时提交草稿代码想跳过 Git 钩子：`git commit -m "WIP" --no-verify`（记得提 PR 前修复）。
- **参与共建**：欢迎直接提 Issue 吐槽或发 PR，或者贴出你的 Fork 分支！所有 PR 都会在 GitHub Actions 双平台自动验货。

---

### ❓ 常见问题与边界（FAQ & Non-Goals）

- **只支持 Antigravity 客户端吗？Cursor / Claude Code / 普通 Python 项目能用吗？**
  CLI 体检（`setup` / `audit-code` / `verify` / `fork-inspect`）、原子快照与 Git 钩子**不绑定任何 IDE**，任意 Python 3.9+ 工程开箱即用；5 阶段 Lifecycle Hooks 遵循标准 `stdin/stdout` JSON 协议，原生适配 Antigravity 2.0+ 及其他兼容 stdio JSON 钩子的客户端。
- **会联网上传代码或收集遥测数据吗？**
  **绝不。** AGY Core 100% 本地运行、零三方依赖、零外网遥测请求。安全策略详见 [SECURITY.md](SECURITY.md)。
- **如果不想用了，怎么彻底卸载？**
  执行 `pip uninstall agy-core` 即可；若曾安装全局 Hook，还原 `~/.gemini/antigravity/hooks.json.bak` 即可秒级恢复原状。

---

<a id="english"></a>

## English

### Why AGY Core?

Using AI to write a 30-line script is effortless. Using AI to build and maintain real projects over long sessions quickly hits 4 painful walls:

1. **Broken code with no safety net**: The agent edits 8 files, breaks something subtle, and you have no clean snapshot to roll back to.
2. **Silent `except: pass` lies**: To make a script "stop crashing," the agent swallows exceptions silently and reports everything is working.
3. **Context bloat & amnesia**: Long conversations burn tokens, hit context cliffs, and forget architectural decisions you made 20 turns ago.
4. **Unverified "all tests passed" claims**: The agent skips real test execution or modifies files without running regression checks.

**AGY Core** turns soft prompt guidelines into **deterministic, zero-dependency Python runtime guardrails** (pure standard library, cross-platform Windows + POSIX).

> **Who is this for?** If you only ask AI for quick 30-line snippets, you don't need this. But once you rely on AI agents to maintain real codebases across long, multi-window sessions, AGY Core is the black box and safety belt that keeps them from going off the rails.

### Without vs. With AGY Core

| Pain Point | Prompt-Only Agent | With AGY Core |
| :--- | :--- | :--- |
| **Silent exception swallowing** | `except: pass` hides real bugs | `audit-code` catches exact file & line via Python AST |
| **Risky refactors** | Manual undo across chat history | Atomic `SnapshotManager` checkpoints & instant rollback |
| **Context bloat / multi-session races** | Conflicting state edits & forgotten constraints | Cross-process `file_lock` + `STATE.md` continuity + token budget breakers |
| **Broken hook scripts** | One bad edit bricks IDE tool calls | Fail-open `agy_hook_shim.py` runs from isolated `runtime/releases/` |
| **Adopting community forks** | Reading huge diffs blindly | `fork-inspect` outputs AST symbol deltas + hardcoded-path warnings |

### 30-Second Quick Start (Works on Any Python Project)

No specific IDE required—try it on any existing codebase in 30 seconds:

```bash
pip install git+https://github.com/mistriver-lab/agy-core.git
cd your-project
agy-gatekeeper setup --dir .
```

You get an immediate workspace health check, baseline snapshot, and silent-exception scan:

```text
================================================================
🚀 AGY Core Onboarding & Setup Summary
================================================================
Target Workspace : /path/to/your-project
Python / Git     : Python 3.11.9 | git=OK
Detected Clients : antigravity
Actions Taken    : create:STATE.md, create:.agents/rules/GEMINI.md, create:baseline_snapshot
Code Health Scan : 2 issues (2 silent except:pass)
Global Hooks     : skipped
================================================================
```

### Before & After in Action

1. **Catching hidden `except: pass` lies (`audit-code`)**:
   - **Before**: Agent hides a crash behind `except Exception: pass` and claims "Fixed!".
   - **After**: `agy-gatekeeper audit-code` flags the exact file & line via AST and blocks release (`🔴 src/sync_worker.py:42 -> silent except:pass`).
2. **Stopping infinite retry loops (`PreToolUse` hook)**:
   - **Before**: Agent burns tokens repeating the same failing command 10 times.
   - **After**: Hook returns `{"decision": "deny"}` after 4 identical failures and forces a root-cause reset.
3. **Adopting community forks safely (`fork-inspect`)**:
   - **Before**: Manually reading 1,000-line diffs and accidentally importing someone else's local paths.
   - **After**: `fork-inspect` prints exact AST symbol additions (`+BaseRule.fast_guard`) and warns on any hardcoded user paths.

### What's New in v0.4.0

- **Thin-Stub Runtime Delegate (`runtime_manage.py`) & Template Drift Guard**: Allows child workspaces to delegate `manage.py` dynamically to `agy-core` as a single source of truth; adds `sync_blank_template()` and `audit_project_drift()` to prevent derived-file drift.
- **Substrate Write Isolation (`global_hook_engine.py`)**: Enforces 4-quadrant `PreToolUse` write boundaries so business workspaces cannot accidentally mutate core substrate repos or global config paths.
- **3-Stage Release Pipeline (`gatekeeper ship`)**: Chains `audit-code` → `verify --mode quick --fast` → `hook-release` with fail-fast stops and `--dry-run` preview.
- **Unified Fleet Drift Auditing (`fleet-audit`)**: Consolidates `template_drift` and `summary.template_drift_apps` across both Python API and CLI outputs, plus `sync-blank-template`.
- **Full History**: See [CHANGELOG.md](CHANGELOG.md) for `v0.3.0` (`entry_points` plugin inversion, 4-profile context budget matrix, 3-tier memory routing) and earlier releases.

### CLI Quick Reference

| Command | Purpose |
| :--- | :--- |
| `agy-gatekeeper setup --dir .` | Onboard any project with baseline snapshot & health scan |
| `agy-gatekeeper audit-code` | Catch silent `except: pass` via Python AST |
| `agy-gatekeeper verify --if-changed` | Run impact-analyzed real tests on modified code |
| `agy-gatekeeper ship [--dry-run]` | Run 3-stage fail-fast release (`audit-code → verify → hook-release`) |
| `agy-gatekeeper hook-release / hook-rollback` | Atomically publish or roll back global hook runtime |
| `agy-gatekeeper fleet-audit --json` | Read-only multi-project alignment & template drift audit |
| `agy-gatekeeper fork-inspect main <branch>` | AST symbol diff & hardcoded-path scanner for forks |
| `agy-gatekeeper memory search <query>` | Recall historical decisions & constraints from local SQLite store |

### 6 Core Pillars

1. **5-Stage Fail-Open Lifecycle Hooks** ([global_hook_engine.py](agy_builder/global_hook_engine.py), [agy_hook_shim.py](agy_builder/agy_hook_shim.py)): `SessionStart`, `PreInvocation`, `PreToolUse`, `PostInvocation`, and `Stop` hooks loaded from atomic release snapshots.
2. **AST Anti-Hypocrisy & Impact-Analyzed Testing** ([anti_hypocrisy.py](agy_builder/anti_hypocrisy.py), [gatekeeper.py](agy_builder/gatekeeper.py), [test_impact_analyzer.py](agy_builder/test_impact_analyzer.py)): Blocks silent `except: pass` and runs targeted verification suites.
3. **Cross-Process Locks & Atomic Snapshots** ([file_lock.py](agy_builder/file_lock.py), [atomic_fs.py](agy_builder/atomic_fs.py), [snapshot_manager.py](agy_builder/snapshot_manager.py)): Safe concurrent state updates and instant rollback.
4. **Cross-Session Continuity & Token Guard** ([state_manager.py](agy_builder/state_manager.py), [session_memory.py](agy_builder/session_memory.py), [context_budget.py](agy_builder/context_budget.py)): Keeps active context lean and preserves decisions across windows.
5. **Model Calibration & Trajectory Evaluation** ([model_calibration_gate.py](agy_builder/model_calibration_gate.py), [trajectory_evaluator.py](agy_builder/trajectory_evaluator.py)): Right-sizes model/thinking tiers and validates tool-call trajectories.
6. **Fork Scout & Clean Open-Source Sync** ([fork_scout.py](agy_builder/fork_scout.py), [opensource_sync.py](agy_builder/opensource_sync.py)): Inspects fork branches via AST diff + `git worktree` sandboxes so community improvements can be safely extracted.

### Contributor Setup, Hook Release, Plugins & License

```bash
git clone https://github.com/mistriver-lab/agy-core.git
cd agy-core
pip install -e ".[dev]"
pytest -m "not slow and not real_bus" -q
```

- **Atomic Hook Release**:
  ```bash
  python -m agy_builder.gatekeeper setup --install-hooks
  python -m agy_builder.gatekeeper hook-release   # py_compile + import smoke + hook gate tests -> atomic runtime/releases/ publish
  python -m agy_builder.gatekeeper hook-status
  ```
- **Plugin Injection (`pyproject.toml`)**: Expose CLI modules under `[project.entry-points."agy_core.plugins"]` (`register_subparsers` + `dispatch`) and custom project templates under `[project.entry-points."agy_core.templates"]`.
- **Escape Hatch (If a hook blocks you unexpectedly)**:
  - Roll back the global hook release in one second: `python -m agy_builder.gatekeeper hook-rollback`
  - Inspect hook shim diagnostics: `~/.gemini/antigravity/logs/hook_failures.log`
  - Bypass local Git pre-commit checks for WIP commits: `git commit -m "WIP" --no-verify`

### FAQ & Compatibility

- **IDE-agnostic?** Yes. CLI commands (`setup`, `audit-code`, `verify`, `fork-inspect`), snapshots, and Git hooks work on any Python 3.9+ repo regardless of editor. The 5-stage lifecycle hooks speak standard `stdin/stdout` JSON for Antigravity 2.0+ and compatible hosts.
- **Any telemetry or network calls?** None. 100% local, zero runtime dependencies. See [SECURITY.md](SECURITY.md) for our threat model and reporting policy.
- **Clean uninstall?** Run `pip uninstall agy-core` and (if global hooks were installed) restore `~/.gemini/antigravity/hooks.json.bak`.

See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md), and [docs/specs/README.md](docs/specs/README.md). Licensed under [MIT](LICENSE).
