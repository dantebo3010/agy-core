"""
Antigravity 2.0 & Gemini Project Builder - Templates & Skills Registry
"""
import logging
import threading
from importlib.metadata import entry_points
from typing import Dict, List
from .models import ProjectTemplate, SkillConfig, MCPServerConfig, RuleConfig, SubagentConfig
from .embedded_manager import get_lifecycle_skill_content

_registry_logger = logging.getLogger("agy_builder.templates_registry")

# 已收归客户端原生能力或全局规则/Hook，严禁再默认复制到业务项目私有目录的旧通用技能
LEGACY_GENERIC_SKILLS = ("generative-ui-expert", "git-workflow-pro", "security-auditor")

AVAILABLE_MCPS: Dict[str, MCPServerConfig] = {
    "github": MCPServerConfig(
        name="github",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-github"],
        env={"GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_TOKEN}"},
        description="GitHub 官方工具集：支持自动创建 Issue、提 PR、触发 Actions 与仓库巡检"
    ),
    "puppeteer": MCPServerConfig(
        name="puppeteer",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-puppeteer"],
        description="Puppeteer 浏览器自动化：支持无头渲染、截图、网页交互测试与抓取"
    ),
    "filesystem": MCPServerConfig(
        name="filesystem",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", "./src", "./docs"],
        description="本地安全文件系统网关：受控目录读写与结构分析"
    ),
    "sqlite": MCPServerConfig(
        name="sqlite",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-sqlite", "./data/app.db"],
        description="SQLite 数据库交互工具：表结构探查、只读分析与 SQL 执行"
    ),
    "fetch": MCPServerConfig(
        name="fetch",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-fetch"],
        description="通用 HTTP 请求工具：直接提取外部 API 与 Markdown 网页内容"
    ),
    "brave-search": MCPServerConfig(
        name="brave-search",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-brave-search"],
        env={"BRAVE_API_KEY": "${BRAVE_API_KEY}"},
        description="Brave 搜索引擎：为 Agent 赋予实时互联网网页搜索能力"
    ),
    "chrome-devtools": MCPServerConfig(
        name="chrome-devtools",
        command="npx",
        args=["-y", "chrome-devtools-mcp@latest", "--slim", "--headless", "--no-usage-statistics"],
        description="Google Chrome DevTools MCP (Slim)：无截图直读 Console 报错栈、Network 请求与性能指标，仅限 Web 联调项目按需挂载"
    ),
    "stitch": MCPServerConfig(
        name="stitch",
        command="npx",
        args=["-y", "stitch-mcp"],
        env={"STITCH_API_KEY": "${STITCH_API_KEY}"},
        description="Google Stitch MCP（按需选装）：连接 Google Stitch 生成/同步多页高质感 UI 与 DESIGN.md 规范，仅用于从 0 视觉设计工程"
    )
}

AVAILABLE_SKILLS: Dict[str, SkillConfig] = {
    "web-dev-expert": SkillConfig(
        id="web-dev-expert",
        name="全栈现代化 Web 开发专家",
        category="开发工程",
        description="精通 React / Vite / FastAPI / Node.js 全栈架构，负责组件设计、RESTful/GraphQL API 与状态管理。",
        files={
            "SKILL.md": """---
name: web-dev-expert
description: 全栈 Web 开发专家技能，专注于 React/Vite 前端、FastAPI/Node 后端的高性能全栈架构设计与调试。
---

# Web Development Expert Skill

## 核心职责
1. **前端工程**: 遵循 React 18+ 最佳实践，严格使用 TypeScript / Tailwind CSS。
2. **后端架构**: FastAPI 异步设计，Pydantic v2 数据模型校验与 OpenAPI 文档生成。
3. **联调与测试**: 自动生成前后端联调测试用例，并在工件中呈现 API 架构图。
"""
        }
    ),
    "antigravity-video-studio": SkillConfig(
        id="antigravity-video-studio",
        name="反重力 AI 视频全流程工坊",
        category="多模态创作",
        description="专为反重力客户端定制，覆盖分镜设计、ChatGPT/Midjourney 首帧提示词、Gemini/Veo 运镜词与物理渲染合成。",
        files={
            "SKILL.md": """---
name: antigravity-video-studio
description: 反重力 AI 视频全流程工坊，支持分镜剧本拆解、Gemini 运镜词设计、热文件夹自动检测与反重力物理渲染。
---

# Antigravity Video Studio Skill

## 工作流程
1. **剧本分镜分解**: 自动输出机位、光影、运镜速度与 Prompt 矩阵。
2. **多模态工件**: 使用 ```carousel 轮播呈现各分镜首帧与动效参数。
3. **物理渲染调度**: 调度本地 FFmpeg 与音频引擎进行慢动作、倒放与深空转场合成。
"""
        }
    ),
    "prompt-master-gemini": SkillConfig(
        id="prompt-master-gemini",
        name="Gemini 提示词与思考链架构师",
        category="AI 调优",
        description="专为 Gemini 2.0 / 3.0 设计的高级 Prompt 与思维链优化器，最大化利用长上下文与多模态能力。",
        files={
            "SKILL.md": """---
name: prompt-master-gemini
description: Gemini 提示词架构师，深度调优 System Instructions、Few-Shot 示例与结构化输出格式。
---

# Gemini Prompt Master

## 规范指南
- 针对 Gemini 2.0/3.0，优先使用 Markdown 层次化语义结构。
- 多模态任务中，使用结构化标签 `<context>`, `<multimodal_input>`, `<task_constraints>`。
"""
        }
    ),
    "data-intelligence-ops": SkillConfig(
        id="data-intelligence-ops",
        name="数据智能与自动化清洗引擎",
        category="数据科学",
        description="覆盖 Pandas / Polars / BigQuery 数据管道，自动化异常检测、数据质量校验与可视化图表生成。",
        files={
            "SKILL.md": """---
name: data-intelligence-ops
description: 数据智能工程技能，自动生成高鲁棒性 ETL 流水线、数据质量校验规则与交互式分析报表。
---

# Data Intelligence Ops

## 核心任务
1. **数据校验**: 自动化缺失值、离群点与 Schema 漂移检测。
2. **分析报表**: 结合 Mermaid 与 Markdown 表格生成数据洞察工件。
"""
        }
    ),
    "generative-ui-expert": SkillConfig(
        id="generative-ui-expert",
        name="生成式 UI 与内联 HTML 工件专家",
        category="前端交互",
        description="专为 Antigravity 2.11.0 打造，负责构建直接在聊天面板内联交互的 HTML/CSS/JS 微应用、可视化大屏与交互式部件。",
        files={
            "SKILL.md": """---
name: generative-ui-expert
description: 生成式 UI (Generative UI) 专家技能，专精于在 Antigravity 2.11+ 中输出可直接在对话流中内联交互的 HTML/JS 工件。
---

# Generative UI Expert Skill (Antigravity 2.11+)

## 核心设计规范
1. **独立自包含**: 生成的 HTML 部件应自包含 CSS 与 JS（或通过公共 CDN 引入 Tailwind / Chart.js 等常用库）。
2. **内联交互**: 支持按钮点击、表单输入、实时图表联动、状态切换与本地 LocalStorage 存储。
3. **响应式与主题适配**: 默认支持自适应暗色/亮色主题，适配不同宽度对话框。
4. **安全沙箱**: 遵循受限沙箱策略，不依赖外部不可信未授权资源。
"""
        }
    ),
    "audio-multimodal-processor": SkillConfig(
        id="audio-multimodal-processor",
        name="音频与多模态流处理专家",
        category="多模态 AI",
        description="覆盖音频文件附件解析、语音转写（ASR）、音频特征提取、音效合成与跨模态对齐。",
        files={
            "SKILL.md": """---
name: audio-multimodal-processor
description: 音频多模态处理技能，适配 Antigravity 2.10+ 音频附件，支持音频文件解析、音效生成与多模态时序对齐。
---

# Audio Multimodal Processor Skill

## 工作规范
1. **音频附件解析**: 支持 wav, mp3, ogg, m4a 等格式附件的直接语义提取与波形时序特征分析。
2. **多模态对齐**: 将音频分段打标并与分镜剧本（Storyboard）或字幕精确对齐。
3. **语音交互**: 结合客户端语音听写（/voice）支持高效率人机对话。
"""
        }
    ),
    "security-auditor": SkillConfig(
        id="security-auditor",
        name="反重力安全护栏与代码审计",
        category="安全风控",
        description="检测越权指令、敏感凭据泄露风险，并在执行高危操作前强制申请审批与沙箱隔离，支持 MCP 富文本执行预览审查。",
        files={
            "SKILL.md": """---
name: security-auditor
description: 安全审计与防灾技能，防止误删生产数据、密钥外泄，并执行静态代码安全分析与 MCP 执行预览审查。
---

# Security Auditor Skill

## 强制检查
- 检查代码中是否存在硬编码 Secret / Token。
- 拦截未加限制的 `rm -rf`, `DROP TABLE`, `DELETE FROM` 指令。
- **MCP 富文本预览**: 在触发外部工具修改前，生成清晰的入参与预期变更摘要卡片供用户预览。
"""
        }
    ),
    "git-workflow-pro": SkillConfig(
        id="git-workflow-pro",
        name="Git 团队协作与 CI/CD 流程",
        category="DevOps",
        description="规范 Conventional Commits 提交格式、配合 Antigravity 2.10+ 侧边栏原生 Git 面板执行 Staged 暂存与 VCS Diff 管理。",
        files={
            "SKILL.md": """---
name: git-workflow-pro
description: 专业的 Git 与 CI/CD 协作技能，规范分支管理、自动化 Changelog 生成、侧边栏 Git-native 交互与 Worktree 协作。
---

# Git Workflow Pro Skill

## 提交流程与侧边栏协作
- 使用标准语义化提交：`feat:`, `fix:`, `refactor:`, `chore:`, `docs:`。
- 配合 Antigravity 2.10+ 侧边栏 Git 面板进行差异比对（VCS Diff）与暂存（Staging）。
- 支持 `git gtr pr` Worktree 隔离开发与原子提交。

## GitHub 权限与交互契约 (Antigravity 2.0+ permissioned-github)
- 当在智能体环境中调用 `gh` CLI 或执行 Git 远程操作遇到受限时，严格按照 Antigravity 官方受控权限格式发起请求：
  `<command-binary>.<action>(<resource_json>)`
  - 创建 Issue/PR: `gh.create({"org": "...", "repo": "...", "issue": "*"})`
  - 评审/评论 PR: `gh.update({"org": "...", "repo": "...", "pr": "<pr_id>"})`
  - 批准 PR: `gh.approve({"org": "...", "repo": "...", "pr": "<pr_id>"})`
  - 仓库读取: `git.read({"org": "...", "repo": "...", "contents": "*"})`
"""
        }
    ),
    "project-lifecycle": SkillConfig(
        id="project-lifecycle",
        name="项目自主生命周期与版本快照管理",
        category="生命周期与安全",
        description="赋予工程在反重力对话中通过自然语言实现自主创建快照、秒级安全回退、全科健康体检与自适应演进升级的能力。",
        files={
            "SKILL.md": get_lifecycle_skill_content()
        }
    ),
    "job-hunter-expert": SkillConfig(
        id="job-hunter-expert",
        name="AI 智能求职与全自动应聘专家",
        category="求职自动化",
        description="专为反重力 2.0 定制的高级求职技能，支持 Boss直聘/猎聘/LinkedIn 职位海选、两阶段 AI 匹配打分与高情商破冰语生成。",
        files={
            "SKILL.md": """---
name: job-hunter-expert
description: AI 智能求职与自动化投递专家技能，支持跨平台职位采集、两阶段 AI 匹配度打分与人机协同安全投递。
---

# Job Hunter Expert Skill

## 核心职责与工作流
1. **多源职位采集**: 采集 Boss直聘、猎聘、前程无忧及远程工作职位。
2. **两阶段 AI 智能打分**: 
   - 阶段 1: 基础硬性条件快速初筛 (技术栈、学历、经验)。
   - 阶段 2: 结合完整简历深度多维打分 (匹配度、成长性、薪资待遇)。
3. **破冰语生成**: 基于目标 JD 特点和候选人核心亮点，自动生成高情商、定制化的沟通打招呼文案。
4. **风控与安全**: 严格限制投递频率（15~40s 随机休眠），支持人工审批流确认。
"""
        }
    ),
    "resume-tailor": SkillConfig(
        id="resume-tailor",
        name="ATS 简历逆向工程与动态优化师",
        category="求职自动化",
        description="逆向主流招聘 ATS 系统，提取职位核心关键词并动态调优 Markdown 简历，突出候选人匹配度。",
        files={
            "SKILL.md": """---
name: resume-tailor
description: ATS 简历动态定制与关键词优化技能，提升简历通过率与初筛命中率。
---

# Resume Tailor Skill

## 核心功能
- **关键词提取**: 深度解析目标职位 JD 的必备技能、优先项与加分项。
- **简历重构**: 在完全保留真实性的前提下，重构 Markdown 简历的表述方式，量化项目成果（STAR 法则）。
- **差异对比**: 使用 Mermaid 图表或 Markdown Diff 呈现优化前后命中率变化。
"""
        }
    ),
    "honglou-director": SkillConfig(
        id="honglou-director",
        name="红楼长篇创作一体化总控台",
        category="文学创作",
        description="支持自然语言触发四阶工序：预演、自检、开始、审查与全景状态看板。",
        files={
            "SKILL.md": """---
name: honglou-director
description: 红楼长篇同人创作与质检一体化总控技能。支持自然语言触发：预演、自检、开始、审查、一键推进、状态查询等。
---
# 红楼长篇创作一体化总控台
"""
        }
    ),
    "honglou-gatekeeper": SkillConfig(
        id="honglou-gatekeeper",
        name="红楼金牌责编独立质检审查者",
        category="文学创作",
        description="严格执行四层制衡盲审（原著/读者/商业/AI结构与VAR动词算子），只审不改。",
        files={
            "SKILL.md": """---
name: honglou-gatekeeper
description: 红楼金牌责编独立质检审查技能。严格执行四层制衡盲审，只审不改。
---
# 红楼独立质检审查者
"""
        }
    ),
    "honglou-dashboard": SkillConfig(
        id="honglou-dashboard",
        name="红楼章节交付 Generative UI 看板",
        category="交付可视化",
        description="呈现过审徽章、四维雷达图、VAR 动词流曲线及一键复制纯净文本卡片。",
        files={
            "SKILL.md": """---
name: honglou-dashboard
description: 红楼章节交付 Generative UI 仪表盘技能。
---
# 红楼 Generative UI 交付仪表盘技能
"""
        }
    ),
    "token-guard": SkillConfig(
        id="token-guard",
        name="Token 健康度巡检与高水位熔断护卫",
        category="系统治理与降本",
        description="实时监控长程会话步数与上下文膨胀，防止几何级数 Token 浪费，支持秒级巡检与换窗减负预警。",
        files={
            "SKILL.md": """---
name: token-guard
description: 反重力客户端专属的 Token 消耗监控、健康度巡检与上下文高水位熔断技能。
---

# Token Guard (反重力 Token 消耗监控与熔断护卫技能)

## 自动化巡检命令
```powershell
python ~/.gemini/config/skills/token-guard/scripts/token_guard.py
```
"""
        }
    ),
}

AVAILABLE_RULES: Dict[str, RuleConfig] = {
    "adaptive-model-protocol": RuleConfig(
        id="adaptive-model-protocol",
        title="智能体运行环境模型自适应感知协议 (Gemini 3.8/3.7)",
        trigger="always_on",
        content="""---
trigger: always_on
description: 针对 Gemini 3.8 / 3.7 及多模态大模型的自适应感知与动态调优协议。
---
# 智能体运行环境模型自适应感知协议 (Adaptive Model Protocol)

本工程支持在运行时自适应感知宿主大模型版本，并动态切换执行策略：

## 1. 模型感知与特征矩阵 (Dynamic Sensing Matrix)
- **当运行在 Gemini 3.8 Flash / Pro 等高阶思考模型时**：
  1. **防极速压缩律 (Anti-Compression Dwell)**：针对 3.8 追求极速解决任务的倾向，强制在多步行动中保留环境状态、感官与物理受力反馈，禁止剧情/逻辑过快跳步；
  2. **终端高自治闭环**：充分发挥 3.8 在 Terminal-Bench 90.8% 的极致掌控力，复杂环境依赖与端到端测试允许自主排查修复；
  3. **思维链与正文分离**：在 Thinking 区块完成严密利益推演与因果计算，正文输出保持自然高熵与口语化，杜绝书面腔与逻辑连词过度拟合。
- **当运行在 Gemini 3.7 Flash / Pro 模型时**：
  1. **负向词汇强封杀**：严格执行初稿 5 大必杀黑名单，拦截高频套话；
  2. **防上下文漂移**：长对话及时使用 `/clear` 或子代理切分，防止历史 Token 干扰决策。
- **当运行在 Cyber 审计模式时**：
  1. 激活深度静态代码漏洞扫描、零日防御与高危权限拦截。

## 2. 0-Token 质检自愈门禁 (Self-Healing Feedback)
质检脚本或审阅员依据生成文本/代码的生理特征反推问题：
- **字数/信息密度失衡 (< 目标篇幅 85%)** ➔ 自动判定发生 3.8 剧情压缩，触发微观场景驻留扩充；
- **句长方差极低、语法过于对称匀速** ➔ 自动判定发生逻辑过密，触发打断与口语化重塑。
"""
    ),
    "coding-style": RuleConfig(
        id="coding-style",
        title="全栈代码风格与架构规范",
        trigger="model_decision",
        content="""---
trigger: model_decision
description: 现代全栈工程代码规范、类型安全与模块化设计指南。
---
# 全栈代码风格与架构规范

1. **类型安全**: 必须遵循强类型规范（TypeScript strict 模式 / Python 3.10+ Type Hints & Pydantic v2）。
2. **函数设计**: 遵循单一职责（Single Responsibility），纯函数优先，函数长度一般控制在 50 行以内。
3. **注释与文档**: 保留关键算法注释与清晰的 Docstring，对外 API 必须包含清晰的入参/出参说明。
4. **错误处理**: 严禁静默吞掉异常，统一使用结构化异常捕获与友好日志输出。
"""
    ),
    "security": RuleConfig(
        id="security",
        title="安全防护与防灾指引",
        trigger="always_on",
        content="""---
trigger: always_on
---
# 安全防护与防灾指引

1. **凭证保护**: 发现任何含 `API_KEY`, `TOKEN`, `PASSWORD` 的硬编码内容时，主动提醒并引导重构至环境变量。
2. **破坏性指令防御**: 执行包含数据覆盖、表结构变更、磁盘格式化、强制推送 (`git push --force`) 等操作前，必须进行风险预警。
3. **MCP 富文本预览审查**: 在调用外部数据库修改或自动化操作工具前，输出入参及预期变更摘要卡片供用户预览。
"""
    ),
    "token-guard-protocol": RuleConfig(
        id="token-guard-protocol",
        title="Token 上下文健康度与主动熔断守则",
        trigger="always_on",
        content="""---
trigger: always_on
---
# Token 上下文健康度与主动熔断守则

1. **步数阶梯警报**: 步数 ≥ 100 步温和提示准备阶段性归档，步数 ≥ 150 步允许先完成当前正在收尾的任务闭环并更新 `STATE.md` 后再向用户发出温和的【换窗减负提醒】。
2. **脚本替代肉眼**: 严禁连续用 `view_file` 遍历大长文档或工程图纸，必须写 Python 脚本离线比对并只返回摘要。
3. **子代理数据强隔离**: 子代理生成的千字正文或长代码一律写入本地文件，回传主会话文本严禁超过 300 汉字。
"""
    ),
}

PROJECT_TEMPLATES: Dict[str, ProjectTemplate] = {
    "ai-job-hunter": ProjectTemplate(
        id="ai-job-hunter",
        title="💼 AI 智能求职与全自动应聘专家系统 (Job Hunter & ATS)",
        description="汲取 GitHub 2025/2026 最新 BossHunter、JobSpy 与 browser-use 精华，支持全网职位采集、AI 智能打分、简历动态微调与人机协同安全投递。",
        category="智能应聘",
        default_skills=["job-hunter-expert", "resume-tailor", "project-lifecycle"],
        default_rules=["GEMINI.md", "coding-style.md", "security.md", "adaptive-model-protocol.md"],
        default_mcp=["puppeteer", "filesystem", "sqlite", "fetch"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
    "fullstack-web": ProjectTemplate(
        id="fullstack-web",
        title="🚀 全栈 Agentic Web 应用 (FastAPI + React)",
        description="现代前后端分离全栈架构，内置 API 自动化文档、Tailwind 样式系统、Generative UI 交互组件与反重力开发规则体系。",
        category="Web 全栈",
        default_skills=["web-dev-expert", "project-lifecycle"],
        default_rules=["GEMINI.md", "coding-style.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem", "github", "puppeteer"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
    "ai-multimodal-studio": ProjectTemplate(
        id="ai-multimodal-studio",
        title="🎬 AI 多模态创作与视频工坊",
        description="专为 Gemini 多模态与反重力物理渲染定制，集成剧情分镜、生图运镜词、音频多模态对齐与本地渲染流水线。",
        category="多模态 AI",
        default_skills=["antigravity-video-studio", "audio-multimodal-processor", "prompt-master-gemini", "project-lifecycle"],
        default_rules=["GEMINI.md", "multimodal-guidelines.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem", "fetch"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
    "data-intelligence": ProjectTemplate(
        id="data-intelligence",
        title="📊 数据智能与 MLOps 管道",
        description="支持现代数据科学与自动化 ETL 分析，内置数据质量规则、Jupyter/Notebook 交互与数据治理指南。",
        category="数据智能",
        default_skills=["data-intelligence-ops", "prompt-master-gemini", "project-lifecycle"],
        default_rules=["GEMINI.md", "data-governance.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem", "sqlite"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
    "custom-skill-package": ProjectTemplate(
        id="custom-skill-package",
        title="🧩 反重力专属 Skill / 插件研发包",
        description="用于开发并分发自定义反重力 2.0 技能（Skills）、规则包与 MCP 扩展，附带测试验证用例。",
        category="扩展开发",
        default_skills=["prompt-master-gemini", "project-lifecycle"],
        default_rules=["GEMINI.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem"],
        suggested_models={"master": "pro", "subagent": "flash_lite"}
    ),
    "antigravity-plugin-bundle": ProjectTemplate(
        id="antigravity-plugin-bundle",
        title="📦 反重力 2.0 官方标准插件分发包 (Plugin Bundle)",
        description="专为团队分发打造的 Antigravity 2.0 官方标准插件包，聚合 plugin.json 清单、命名空间 Skills、作用域 Rules、Hooks 与 MCP 配置。",
        category="插件扩展",
        default_skills=["prompt-master-gemini", "project-lifecycle"],
        default_rules=["GEMINI.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
    "universal-agent-starter": ProjectTemplate(
        id="universal-agent-starter",
        title="⚡ 通用极简 Agent 工作区",
        description="轻量、纯净的 Antigravity 2.11+ & Gemini 3.8/3.7 起步项目，具备最完备的 .agents 骨架、Generative UI 与工件支持。",
        category="通用开发",
        default_skills=["project-lifecycle"],
        default_rules=["GEMINI.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
    "creative-novel-swarm": ProjectTemplate(
        id="creative-novel-swarm",
        title="📖 长篇小说与剧情推演一体化工程 (Creative Novel & Swarm Gatekeeper)",
        description="基于反重力 2.11+ 子代理集群与审作分离架构，内置写手子代理 (writer)、金牌责编独立盲审子代理 (gatekeeper)、四阶状态机防抢跑闸口与 Generative UI 看板。",
        category="文学创作",
        default_skills=["honglou-director", "honglou-gatekeeper", "honglou-dashboard", "project-lifecycle"],
        default_rules=["GEMINI.md", "00-quota-guard.md", "01-creative-agents.md", "02-gatekeeper-rules.md", "adaptive-model-protocol.md"],
        default_mcp=["filesystem"],
        suggested_models={"master": "pro", "subagent": "flash"}
    ),
}


_PLUGIN_TEMPLATES_LOADED = False
_PLUGIN_LOAD_LOCK = threading.Lock()


def _load_plugin_templates() -> None:
    """从 agy_core.templates 扩展点动态合并外部或私有模板元数据。"""
    try:
        eps = entry_points(group="agy_core.templates")
    except Exception as exc:
        _registry_logger.warning("读取 templates 扩展点失败: %s", exc)
        return
    for ep in eps:
        try:
            mod = ep.load()
        except Exception as exc:
            _registry_logger.warning("加载模板扩展点 [%s] 失败: %s", ep.name, exc)
            continue
        skill_cfgs = getattr(mod, "SKILL_CONFIGS", None)
        if isinstance(skill_cfgs, dict):
            dict.update(AVAILABLE_SKILLS, skill_cfgs)
        rule_cfgs = getattr(mod, "RULE_CONFIGS", None)
        if isinstance(rule_cfgs, dict):
            dict.update(AVAILABLE_RULES, rule_cfgs)
        tpl_cfg = getattr(mod, "TEMPLATE_CONFIG", None)
        if isinstance(tpl_cfg, ProjectTemplate):
            dict.__setitem__(PROJECT_TEMPLATES, tpl_cfg.id, tpl_cfg)


def _ensure_plugin_templates_loaded() -> None:
    global _PLUGIN_TEMPLATES_LOADED
    if _PLUGIN_TEMPLATES_LOADED:
        return
    with _PLUGIN_LOAD_LOCK:
        if _PLUGIN_TEMPLATES_LOADED:
            return
        _PLUGIN_TEMPLATES_LOADED = True
        _load_plugin_templates()


class _LazyPluginDict(dict):
    """按需触发外部模板插件装载的 dict 代理，避免模块 import 阶段冷启动加载重型私有模板。"""

    def __getitem__(self, key):
        if not super().__contains__(key):
            _ensure_plugin_templates_loaded()
        return super().__getitem__(key)

    def get(self, key, default=None):
        if not super().__contains__(key):
            _ensure_plugin_templates_loaded()
        return super().get(key, default)

    def __contains__(self, key):
        if super().__contains__(key):
            return True
        _ensure_plugin_templates_loaded()
        return super().__contains__(key)

    def __iter__(self):
        _ensure_plugin_templates_loaded()
        return super().__iter__()

    def __len__(self):
        _ensure_plugin_templates_loaded()
        return super().__len__()

    def keys(self):
        _ensure_plugin_templates_loaded()
        return super().keys()

    def values(self):
        _ensure_plugin_templates_loaded()
        return super().values()

    def items(self):
        _ensure_plugin_templates_loaded()
        return super().items()

    def copy(self):
        _ensure_plugin_templates_loaded()
        return super().copy()

    def __repr__(self):
        _ensure_plugin_templates_loaded()
        return super().__repr__()

    def __eq__(self, other):
        _ensure_plugin_templates_loaded()
        return super().__eq__(other)

    def pop(self, *args):
        _ensure_plugin_templates_loaded()
        return super().pop(*args)

    def setdefault(self, key, default=None):
        if not super().__contains__(key):
            _ensure_plugin_templates_loaded()
        return super().setdefault(key, default)


AVAILABLE_SKILLS = _LazyPluginDict(AVAILABLE_SKILLS)
AVAILABLE_RULES = _LazyPluginDict(AVAILABLE_RULES)
PROJECT_TEMPLATES = _LazyPluginDict(PROJECT_TEMPLATES)
