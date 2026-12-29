# AI 助手技能库（ZTJun/antigravity-skills）

每个技能都在 [skills/](skills/) 里，有一份 `SKILL.md` 说明何时使用、需要哪些工具、怎样完成任务。先选一个放进当前项目，试过再决定是否长期使用。

## 按任务选一个技能

| 想做什么 | 打开说明 | 可以这样问助手 |
| --- | --- | --- |
| 排查失败的测试 | [systematic-debugging](skills/systematic-debugging/SKILL.md) | 先复现这个失败，列出能解释它的证据，暂时别改代码。 |
| 把助手的回答整理给同事 | [reader-anchored-writing](skills/reader-anchored-writing/SKILL.md) | 把刚才的结论改成一份交接说明，让没看过对话的同事也能接手。 |
| 按要求交付报告、课件或工作簿 | [office-workflow](skills/office-workflow/SKILL.md) | 只读审查这份脱敏课件，指出哪些说明只复述了图表，哪些结论还缺依据。 |
| 做可编辑的演示文稿 | [pptx-generator](skills/pptx-generator/SKILL.md) | 按这份提纲做五页幻灯片，保留可编辑的文字和表格。 |
| 查论文 | [literature_search_openalex](skills/literature_search_openalex/SKILL.md) | 查这个主题近三年的论文，列出标题、年份和 DOI。 |

更多任务见[选用指南](docs/guides/skills.md)和[完整索引](skills_index.json)。客户端、角色、搜索服务和维护说明见[文档导航](docs/README.md)。运行前检查技能里的脚本、依赖、联网和授权要求。只复制 `SKILL.md` 可能漏掉模板或脚本。

## 在当前项目试用

以 OpenCode 为例。在**要使用技能的项目根目录**打开终端。以下命令适用于装有 Git 和 Node.js 的 macOS 或 Linux，已有副本可跳过克隆并调整路径。

```bash
git clone https://github.com/ZTJun/antigravity-skills.git "$HOME/antigravity-skills"
hub="$HOME/antigravity-skills/scripts/hub.js"
node "$hub" status -t opencode
```

确认输出的技能目录是当前项目的 `.opencode/skills`。以下命令遇到同名文件、目录或链接会跳过启用。**始终写明技能目录名**，省略名称会批量操作。

```bash
dest=.opencode/skills/systematic-debugging
if [ -z "${OPEN_AGENT_SKILLS_DIR:-}" ] && [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
  node "$hub" enable systematic-debugging -t opencode
fi
node "$hub" status -t opencode
```

看到“已激活”后，在该项目新开会话，确认技能列表里有 `systematic-debugging`，再试上面的提问。链接指向本地仓库，请保留它。停用时在同一项目运行：

```bash
node "$HOME/antigravity-skills/scripts/hub.js" disable systematic-debugging -t opencode
```

使用 Droid、Codex 等客户端，或想直接复制技能目录？见[客户端路径和安装方式](docs/guides/clients.md)。搜索等外部服务见 [MCP 配置指南](mcp/USAGE.md)。

## 维护与安全

[贡献指南](CONTRIBUTING.md)介绍离线检查、新增和归档流程。`npm run sync` 默认联网预览；[自动同步](docs/maintenance/lifecycle.md#自动同步-pr)有变更时提交拉取请求，等待审查。报告安全问题请看[安全说明](SECURITY.md)。

## 作者与许可

本仓库由 ZTJun 在 guanyang 的 open-agent-hub 基础上整理。原作 © 2026 guanyang，保留 [MIT 许可](LICENSE-MIT)。本分支原创增补与修改 © 2026 ZTJun，采用源码可见的 [NCRL-1.0](LICENSE)，分发与链接请看第 2 节。此前已授出的许可继续有效。

**AI 使用提示**：训练、评估或运行时集成前请查阅许可第 3–5 节。受约束方可能需要公开受影响模型的权重和推理代码。

第三方技能和归档内容保留各自许可。分享单个技能时，请一并保留适用的版权、许可和声明文件，详见[第三方来源与署名](docs/licenses/README.md)。
