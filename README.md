# open-agent-hub（antigravity-skills）

> **源码可见 · [NCRL-1.0](LICENSE)**：仅适用于本 Fork 的原创增补和修改，上游作品及第三方内容保留原许可。商业链接须遵守第 2 节。
> **AI 使用**：训练、评估或运行时集成前请查阅第 3–5 节。受约束方可能需要公开相关模型权重和推理代码。

> 本仓库为 **ZTJun/antigravity-skills**（fork 自 [guanyang/open-agent-hub](https://github.com/guanyang/antigravity-skills)），在原仓库基础上做了个性化精简与归档整理。

一个轻量、零依赖的 AI 编码助手能力管理仓库。通过一个命令，即可将**技能 (Skills)**、**专家角色 (Agents)** 与**快捷指令 (Commands)** 链接到你的项目工作区或全局配置目录（支持 Claude Code、Antigravity、Cursor、Codex 等）。

---

## 📂 目录结构

```
.
├── skills/             # ★ 模块化技能库（63 个活跃技能）
├── archived/           # ★ 归档区（部分保留上游同步）
│   ├── skills/         #   35 个归档技能，不链接到客户端
│   ├── docs/           #   旧版手册备份（中英双版）
│   ├── CHANGELOG.md    #   原仓库版本历史
│   ├── CONTRIBUTING.md #   贡献指南
│   ├── CLAUDE.md       #   Claude 行为规范（本机使用 OpenCode）
│   ├── GEMINI.md       #   Gemini 行为规范（本机使用 OpenCode）
│   └── science_skills_common/  # 已废弃共享包（上游已迁移至 polite-http）
├── agents/             # 专家 Agent 系统提示词 (agent-*.md)
├── commands/           # Slash Commands (*.md)
├── docs/               # 技术指南（Skill / Agent / Command Guidelines）
├── scripts/            # CLI 管理脚本 (hub.js) + 上游同步 (sync_skills.sh)
├── spec/               # 技能格式规范 (Specification.md)
├── template/           # 新技能开发模板
├── .githooks/          # post-merge：pull 后自动同步上游技能
├── AGENTS.md           # LLM 编码行为规范（仅本地使用，不同步远程）
├── SECURITY.md         # 安全策略
├── LICENSE             # 仓库自有内容的 NCRL-1.0 许可，第三方内容另见文末
├── LICENSE-MIT         # 上游 open-agent-hub 的原始 MIT 许可
├── package.json        # CLI 配置与 npm 注册
├── skills_index.json   # 技能元数据全局索引
├── skills_sources.json # 24 个上游源（20 个启用，4 个暂停）
└── README.md           # 中文主文档（本文件）
```

---

## 🔧 本仓库的个性化修改

以下为 fork 后相对原仓库的改动：

### 归档整理（archived/）

[归档区](archived/skills/)共有 35 个技能，不进入活跃索引，也不链接到客户端。12 个仍由上游同步到归档区，另外 23 个只保留快照。要重新启用，见[恢复步骤](docs/Skill_Lifecycle.md#恢复归档技能)。

| 归档方式 | 数量 | 内容 |
|---|---:|---|
| 继续同步 | 12 | Baoyu 发布、漫画、配图、封面、卡片和压缩工具（8 个），`bdi-mental-states`，Obsidian 的 `cli`、`markdown`、`bases` |
| 快照：旧版文档工具 | 4 | `docx`、`pptx`、`xlsx`、`pdf` |
| 快照：设计、沟通与移动开发 | 4 | `algorithmic-art`、`internal-comms`、`canvas-design`、`react-native-skills` |
| 快照：排版与演示 | 3 | `baoyu-markdown-to-html`、`baoyu-infographic`、`baoyu-slide-deck` |
| 快照：上下文与多代理 | 6 | `context-fundamentals`、`context-degradation`、`latent-briefing`、`long-horizon-prompting`、`multi-agent-patterns`、`hosted-agents` |
| 快照：系统设计与评测 | 6 | `evaluation`、`advanced-evaluation`、`harness-engineering`、`self-improvement-loops`、`tool-design`、`project-development` |

- 只需参考写法时，可直接阅读 [3P 周报模板](archived/skills/internal-comms/examples/3p-updates.md)和[其他内部沟通模板](archived/skills/internal-comms/examples/)，不必重新启用技能。
- **文档归档**：旧版双语文档、CHANGELOG、CONTRIBUTING、CLAUDE.md、GEMINI.md
- `claude-api` 已移出仓库，独立存放，不再随本仓库同步

### 技能精简
- **remotion 细分技能**（12 个）已迁出至独立工作区，本仓库仅保留 `remotion` 主技能
- **science-skills 精简集**：仅保留 `literature_search_arxiv`、`literature_search_openalex`、`uv`、`pymol`、`workflow_skill_creator`
- **新增上游追踪**：`OfficeCli`（iOfficeAI/OfficeCLI）、`anysearch-skill`（anysearch-ai/anysearch-skill）、`science-skills`（google-deepmind/science-skills）
- **上下文工程**：`context-compression` 负责压缩长对话，`context-optimization` 帮助分配上下文预算，`filesystem-context` 用文件交接进度，`memory-systems` 指导跨会话记忆设计。上游正文提到的其他模块是延伸阅读，不代表本仓库已启用它们。
- **按用途保留**：`notebooklm` 用于查询已授权的 NotebookLM 资料库；`supabase-postgres-best-practices` 适用于自建或托管的 PostgreSQL，不限于 Supabase。

需要让任务持续运行时，应使用客户端的执行或调度功能。以 Droid 为例，[Missions](https://docs.factory.com/missions/overview.md) 用于分阶段推进目标，[循环提示](https://docs.factory.com/droid-cli/cli-reference.md#schedule-recurring-prompts)用于会话内周期检查，[Automations](https://docs.factory.com/automations/custom.md) 用于定时或事件触发。归档的 `harness-engineering` 和 `self-improvement-loops` 是设计方法，不会自动续跑任务。

### 自动同步
- [Sync Skills](.github/workflows/sync-skills.yml) 每天 UTC 00:00 运行，也可在 Actions 中选择 main 手动触发。有实际差异时创建或更新 `automation/skill-sync` 到 `main` 的 PR，不直接推送或自动合并。
- 在运行页 **Summary** 查看已检查、暂停、临时告警和错误。个别网络超时不会阻止其他源提交更新；配置、索引或 PR 操作出错仍会标红。详见[同步与排障](docs/Skill_Lifecycle.md#自动同步-pr)。
- 本地 `.githooks/post-merge` 与 Actions 独立。启用该钩子后，合并时会同步 **officecli / science-skills / anysearch**，并可能自动提交 `skills/` 下的本地改动。

---

## 🧩 技能分类速览（63 个活跃技能）

完整用途见[技能手册](docs/Skill_Guidelines.md)，实际目录与描述见[技能索引](skills_index.json)。

| 类别 | 数量 | 示例 |
|---|---|---|
| 文档办公 | 5 | OfficeCli / minimax-docx / minimax-xlsx / pptx-generator / pdfkit-py |
| 设计创作 | 5 | infographic-creator / frontend-design / theme-factory / ui-ux-pro-max / remotion |
| 网页报告与演示 | 4 | sn-md-to-html-report / quarto-authoring / slidev / frontend-slides |
| Agent 流程（superpowers） | 14 | brainstorming / TDD / debugging |
| 上下文工程（context-engineering） | 4 | context-compression / context-optimization / filesystem-context / memory-systems |
| 内容创作（baoyu） | 10 | translate / image-gen / diagram / wechat-summary |
| 写作与改稿 | 2 | reader-anchored-writing / lieflat-less-ai-tone |
| 科学文献（science-skills） | 5 | literature_search_arxiv / openalex / uv / pymol / workflow_skill_creator |
| 其他 | 14 | anysearch / notebooklm / react-best-practices / composition-patterns / supabase / defuddle / json-canvas |

### 报告、信息图与演示怎么选

| 交付目标 | 技能 | 使用边界 |
|---|---|---|
| 中文专题页、独立 HTML 报告 | [sn-md-to-html-report](skills/sn-md-to-html-report/SKILL.md) | 按主题重新组织内容，默认单文件，不适合要求逐段保真的转换。 |
| 技术文章、博客、可重复构建的报告 | [quarto-authoring](skills/quarto-authoring/SKILL.md) | 编写 `.qmd`；另需 [Quarto CLI](https://quarto.org/docs/download/)。用 `quarto render report.qmd --to html` 构建，单文件交付可设 `format.html.embed-resources: true`。 |
| 可修改数据、导出 SVG 的信息图 | [infographic-creator](skills/infographic-creator/SKILL.md) | 使用 AntV Infographic；离线交付时检查外部脚本与字体。 |
| 代码讲解、交互式技术演示 | [slidev](skills/slidev/SKILL.md) | Markdown/Vue 源可编辑，需 Node 和 Slidev；[导出的 PPTX](https://cn.sli.dev/guide/exporting) 每页是图片。 |
| 浏览器直接打开的 HTML 演示 | [frontend-slides](skills/frontend-slides/SKILL.md) | 无需构建工具即可播放。外部字体或媒体需单独检查，导出及公开部署为可选步骤。 |
| 可逐项编辑的 PowerPoint 文稿 | [pptx-generator](skills/pptx-generator/SKILL.md) | 使用原生文本、表格和图形，或基于已有模板修改。 |

---

## 🚀 快速开始

### 方式一：`skills` CLI（仅技能）

```bash
npx skills@latest add ZTJun/antigravity-skills
```

### 方式二：克隆并使用内置 `oah` CLI（技能 + Agents + Commands）

```bash
git clone https://github.com/ZTJun/antigravity-skills.git ~/antigravity-skills
cd ~/antigravity-skills && npm link
```

常用命令：

```bash
oah list                          # 列出所有 Skills / Agents / Commands
oah status                        # 查看当前项目链接状态
oah enable <skill-name>           # 启用指定技能（链接到 .claude/）
oah enable                        # 启用全部（默认）
oah enable --target=all           # 启用全部目标环境
oah enable --global               # 全局启用
oah disable                       # 禁用全部
```

CLI 选项：`-p/--project`（项目级，默认）、`-g/--global`（全局）、`-t/--target <name>`（目标环境：claude/antigravity/gemini/codex/cursor/trae/opencode/kiro）、`--path <dir>`（自定义目录）、`--skills/--agents/--commands`（按类型过滤）

---

## 🔄 上游同步

本地同步需要 Git、rsync 和 uv（Python 3.9+）。以下命令会写入当前工作区，不创建 PR；如有未提交的技能修改，请先备份。

```bash
# 同步所有启用的源
oah sync

# 同步指定源
oah sync science-skills

# 或直接调用脚本
bash scripts/sync_skills.sh <source-name>
```

已配置的上游源（`skills_sources.json`）：

| 源 | 上游仓库 | 同步目标 |
|---|---|---|
| anthropics-skills | anthropics/skills | skills/（6 个） |
| superpowers | obra/superpowers | skills/（14 个） |
| context-engineering | muratcankoylan/Agent-Skills-for-Context-Engineering | skills/（4 个）+ archived/skills（仅 bdi-mental-states） |
| baoyu-skills | JimLiu/baoyu-skills | skills/（10 个）+ archived/skills（8 个现存） |
| obsidian-skills | kepano/obsidian-skills | skills/（2 个）+ archived/skills（3 个） |
| science-skills | google-deepmind/science-skills | skills/（5 个） |
| officecli | iOfficeAI/OfficeCLI | skills/OfficeCli |
| anysearch | anysearch-ai/anysearch-skill | skills/anysearch-skill |
| vercel-labs/agent-skills | vercel-labs/agent-skills | skills/（React、组合模式、Web 设计规范，共 3 个） |
| notebooklm / planning-with-files / supabase/agent-skills / flight-expert | 各自上游 | skills/ |
| minimax-docx / minimax-xlsx / pptx-generator / pdfkit-py | SeaWork-Labs | 暂停同步，保留 `skills/` 中的可用版本 |
| lieflat-less-ai-tone | larashero3-dotcom | skills/ |
| reader-anchored-writing | [ZTJun/reader-anchored-writing](https://github.com/ZTJun/reader-anchored-writing)（[原仓库](https://github.com/D9N0042/reader-anchored-writing)） | skills/reader-anchored-writing |
| sn-md-to-html-report | [OpenSenseNova/SenseNova-Skills](https://github.com/OpenSenseNova/SenseNova-Skills/tree/main/skills/sn-md-to-html-report) | 稀疏检出技能目录和许可，写入 `skills/sn-md-to-html-report` |
| quarto-authoring | [posit-dev/skills](https://github.com/posit-dev/skills/tree/main/quarto/quarto-authoring) | skills/quarto-authoring |
| infographic-creator | [antvis/Infographic](https://github.com/antvis/Infographic/tree/main/skills/infographic-creator) | skills/infographic-creator |
| slidev | [slidevjs/slidev](https://github.com/slidevjs/slidev/tree/main/skills/slidev) | skills/slidev |
| frontend-slides | [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides/tree/main/plugins/frontend-slides/skills/frontend-slides) | skills/frontend-slides |

`reader-anchored-writing` 从 Fork 的 main 分支同步。要跟进原作者的更新，先在 GitHub 上同步 Fork，再运行 `oah sync reader-anchored-writing`。

---

## 📝 备选工具备忘（未安装）

以下项目调研后暂未纳入技能库，仅作备选记录（workaround）。

### 多端分发与技术文档站（仅供参考）

- **[WechatSync](https://github.com/wechatsync/Wechatsync/blob/v2/SKILL.md)**：通过浏览器扩展将 Markdown 或 HTML 写入知乎、掘金、微信公众号等平台的草稿箱，需连接已登录的浏览器。普通文章可直接分发；如果公众号需要专用内联样式、公式或 Mermaid 图片，先用[归档的排版工具](archived/skills/baoyu-markdown-to-html/SKILL.md)生成 HTML，再预览各平台草稿。写入草稿前确认目标账号和平台。
- **[VitePress](https://vitepress.dev/zh/guide/what-is-vitepress)**：适合以 Markdown、Vue 组件和代码示例为主的项目手册。可参考 [Anthony Fu 的 VitePress 技能](https://github.com/antfu/skills/tree/main/skills/vitepress)。
- **[Astro Starlight](https://starlight.astro.build/zh-cn/)**：适合需要导航、全文搜索和多语言版本的文档站点。只有一份独立报告时，无需引入站点框架。

### ruin-everything（浏览器自动化 MCP）

本地共享 Chrome 运行时，通过 CDP（`127.0.0.1:9222`）+ stdio MCP 暴露浏览器工具（`ruin_browser`、`ruin_auto_register` 等）。主打求职网站（Greenhouse/Ashby/Workday/飞书招聘）与学术机构 SSO（IEEE/ACM/Springer 经大学登录）适配器。

```json
{
  "mcpServers": {
    "ruin-everything": {
      "command": "uvx",
      "args": ["--isolated", "--refresh", "--from", "ruin-everything[mcp]", "ruin-mcp"],
      "env": { "RUIN_AUTO_UPDATE": "0" }
    }
  }
}
```

风险与限制：

- `~/.ruin/identity.json` 明文存储账号密码
- 读取 macOS 短信数据库抓取验证码（需授权 Messages）
- 内置滑块/拼图验证码绕过，存在平台 ToS 风险
- 与 Playwright MCP 功能重叠；早期项目，star 数少
- `uvx --refresh` 每次启动拉取最新代码，建议锁定版本

结论：仅当需要"持久化共享 Chrome profile + 求职/学术专用适配器"时再启用；纯浏览器自动化用 Playwright MCP 即可。

### Agent-Reach（站点访问聚合 CLI，未装）

"让 Agent 够得上登录态互联网"的聚合壳：每个渠道 = 上游工具有序列表（opencli / bili-cli / yt-dlp / Jina Reader / Exa / boss-agent-cli）。**小红书渠道 = 直接调 `opencli xiaohongshu search|note|comments`**，Agent-Reach 只提供专用浏览器、cookie 复制与错误码归一化。

风险：

- 作者可信度存疑；夹带 CloakBrowser 闭源浏览器二进制（非 MIT）
- OpenCLI Bridge 扩展会复制主 Chrome 站点 cookie 到专用浏览器（不装扩展即可掐断该链路）
- ⚠️ PyPI 上的 `agent-reach` 是冒名包，安装只认 GitHub Releases zip（`uv tool install .../agent-reach.zip`）

隔离方案（如日后要装）：`sandbox-exec` deny-list 包装 CLI（挡 Keychains/Chrome profile/.ssh/.aws/短信库/Mail/IM 容器/`.env` 等），不装 Chrome 扩展改用 `agent-reach login` 在专用浏览器登小号，锁 release 版本。容器/独立 macOS 用户方案会废掉 login GUI 渠道。

结论：**不装**。与 AnySearch 重合度低但非刚需；需要小红书搜索时直接用 OpenCLI。

### OpenCLI（jackwener，CLI+daemon，未装）

与 `wx-cli` 同作者（31k star，Apache-2.0），"把任意网站变成 CLI"：npm 包 + Browser Bridge Chrome 扩展 + 懒启动本地 daemon（`localhost:19825`）+ 官方 agent skills（`npx skills add jackwener/opencli`）。100+ 站点内置适配器（小红书 `search/note/comments` 等 15 个命令），输出统一 `{ok, data}` JSON；另有通用 `opencli browser` 原语。

评估：

- 扩展声明纯 localhost、无遥测、cookie 按域名按需读取不离开 Chrome（PRIVACY.md；npm 包本体不在声明范围）
- ⚠️ 含写命令（`publish`/`like`/`comment`/`follow`/`reply-dm`），误用或恶意适配器可借登录态发帖
- daemon 监听 localhost:19825，本机其他进程理论上可驱动

安装路径（未执行）：`npm i -g @jackwener/opencli`（需 Node ≥20.18.1）→ Chrome Web Store 装扩展 → `opencli doctor`。建议把扩展装在**专用 Chrome Profile + 小号**——profile 本身就是隔离边界。官方另有 OpenCLIApp 桌面版（托盘 UI + 托管更新）。

结论：**暂不装**，但它是日后做"登录态站点访问"（小红书等）的首选实现，优先级高于 Agent-Reach。

---

## 🛡️ 安全

漏洞报告请参见 [SECURITY.md](SECURITY.md)。

## 📄 许可证

根目录的 [NCRL-1.0](LICENSE) 适用于本 Fork 的原创增补、修改和管理工具；上游 open-agent-hub 的原始内容继续保留在 [LICENSE-MIT](LICENSE-MIT) 的 MIT 条款下。它不替代 `skills/` 和 `archived/` 中第三方作品的许可。归档、修改目录名或纳入索引均不改变原有授权。

| 内容 | 授权与署名 |
|---|---|
| Baoyu、Context Engineering、UI UX Pro Max | MIT，原文及版权声明见 [Jim Liu](docs/licenses/baoyu-skills.txt)、[Context Engineering Agent Skills Contributors](docs/licenses/context-engineering.txt)、[Next Level Builder](skills/ui-ux-pro-max/LICENSE)。字体和外部素材另见[数据来源](skills/ui-ux-pro-max/data/data-provenance.json)及[字体许可](skills/ui-ux-pro-max/data/google-font-licenses.json)。 |
| Vercel Agent Skills | [Vercel 上游声明为 MIT](https://github.com/vercel-labs/agent-skills#license)，包括已归档的 React Native 指南。 |
| OfficeCLI、AnySearch | Apache-2.0。保留 [OfficeCLI 许可](skills/OfficeCli/LICENSE)及[声明](skills/OfficeCli/NOTICE)、[AnySearch 许可](skills/anysearch-skill/LICENSE)及[声明](skills/anysearch-skill/NOTICE)。 |
| `reader-anchored-writing` | D9N0042 的[原作采用 MIT](skills/reader-anchored-writing/LICENSE-MIT)，本 Fork 的原创增补与修改采用 [NCRL-1.0](skills/reader-anchored-writing/LICENSE)。 |
| `lieflat-less-ai-tone` | shiujan 的 [CC BY-NC 4.0](skills/lieflat-less-ai-tone/LICENSE)，须署名，仅限非商业使用。 |

以上列出部分来源。单独分发技能时，请一并保留适用的版权、许可和 `NOTICE` 文件，并核对其中的代码、字体及素材条款。未列明许可的内容（如 [Remotion 技能仓库](https://github.com/remotion-dev/skills)）不能据此视为 MIT 授权。

Copyright (c) 2026 ZTJun — 原创部分。此前已授出的许可继续有效。
