# 按交付成果选择技能

在[技能索引](../skills_index.json)里搜索文件格式或任务关键词，按 `path` 打开对应目录。先读 `SKILL.md` 里的 `description`，再核对输入、输出、依赖和权限。链接命令使用目录名，客户端可能按声明名展示，见[名称对照](Skill_Sources_and_IDs.md)。

## 报告、图表和演示

| 交付目标 | 技能 | 使用前确认 |
| --- | --- | --- |
| 把 Markdown 报告重组为中文专题页 | [sn-md-to-html-report](../skills/sn-md-to-html-report/SKILL.md) | 允许调整原文顺序和结构。 |
| 反复构建技术报告、文章或网站 | [quarto-authoring](../skills/quarto-authoring/SKILL.md) | 使用 `.qmd` 和 [Quarto CLI](https://quarto.org/docs/download/)。 |
| 修改数据后重新导出 SVG 信息图 | [infographic-creator](../skills/infographic-creator/SKILL.md) | 离线交付前检查外部脚本和字体。 |
| 演示代码和交互示例 | [slidev](../skills/slidev/SKILL.md) | 可编辑 Markdown 和 Vue 源文件，[导出的 PPTX](https://cn.sli.dev/guide/exporting) 每页是图片。 |
| 浏览器直接播放幻灯片 | [frontend-slides](../skills/frontend-slides/SKILL.md) | 离线播放前检查字体和媒体。 |
| 在 PowerPoint 里逐项编辑 | [pptx-generator](../skills/pptx-generator/SKILL.md) | 提供模板并指明哪些文字、表格和形状需要编辑。 |

## 写作、长对话和交接

- 要把助手的结论转给其他人，用 [reader-anchored-writing](../skills/reader-anchored-writing/SKILL.md)。已有中文成稿需要检查套话，用 [lieflat-less-ai-tone](../skills/lieflat-less-ai-tone/SKILL.md)，注意非商业限制。
- 要缩短当前对话，用 [context-compression](../skills/context-compression/SKILL.md)。要把大段输出和进度留给下次会话，用 [filesystem-context](../skills/filesystem-context/SKILL.md)。定时执行仍需客户端支持。
- 运行部分上下文技能的示例脚本时需要 Python 3.10 或以上，例如[压缩评估脚本](../skills/context-compression/scripts/compression_evaluator.py)。
- 用 [planning-with-files](../skills/planning-with-files/SKILL.md) 跟踪多步任务时，只有获准的 `verify-plan.py check` 才会启动指定命令。它默认只传入有限的环境变量，仍以调用者权限运行。不可信代码需要另行隔离，详见[验证说明](../skills/planning-with-files/verification.md)。
- 只想参考写法，可直接读[归档的周报模板](../archived/skills/internal-comms/examples/3p-updates.md)，无需恢复技能。

选好后按[客户端指南](Symlink_Maintenance.md)接入。要编写新技能，见[贡献指南](../CONTRIBUTING.md)。

## 第三方来源与署名

感谢 [Anthropic](https://github.com/anthropics/skills)、[Superpowers](https://github.com/obra/superpowers)、[Planning with Files](https://github.com/OthmanAdi/planning-with-files)、[NotebookLM](https://github.com/PleasePrompto/notebooklm-skill)、[Obsidian](https://github.com/kepano/obsidian-skills)、[Supabase](https://github.com/supabase/agent-skills) 等项目作者。可同步来源和复制范围见[来源清单](../skills_sources.json)。

| 内容 | 授权与署名 |
| --- | --- |
| Baoyu、Context Engineering、UI UX Pro Max | MIT，版权声明见 [Jim Liu](licenses/baoyu-skills.txt)、[Context Engineering Agent Skills Contributors](licenses/context-engineering.txt)、[Next Level Builder](../skills/ui-ux-pro-max/LICENSE)。另见[数据来源](../skills/ui-ux-pro-max/data/data-provenance.json)和[字体许可](../skills/ui-ux-pro-max/data/google-font-licenses.json)。 |
| Vercel Agent Skills | [上游声明为 MIT](https://github.com/vercel-labs/agent-skills#license)，包括归档的 React Native 指南。 |
| OfficeCLI、AnySearch | Apache-2.0，保留 [OfficeCLI 许可](../skills/OfficeCli/LICENSE)及[声明](../skills/OfficeCli/NOTICE)、[AnySearch 许可](../skills/anysearch-skill/LICENSE)及[声明](../skills/anysearch-skill/NOTICE)。 |
| reader-anchored-writing | D9N0042 的[原作](https://github.com/D9N0042/reader-anchored-writing)采用 [MIT](../skills/reader-anchored-writing/LICENSE-MIT)，[分支](https://github.com/ZTJun/reader-anchored-writing)的原创增补与修改采用 [NCRL-1.0](../skills/reader-anchored-writing/LICENSE)。 |
| lieflat-less-ai-tone | shiujan 的 [CC BY-NC 4.0](../skills/lieflat-less-ai-tone/LICENSE)，须署名，仅限非商业使用。 |

这里只列出部分来源。归档、改名或纳入索引均不改变授权。分发时请核对代码、字体和素材条款，保留适用的版权声明、许可和 `NOTICE`。对未列明许可的内容（如 [Remotion 技能](https://github.com/remotion-dev/skills)），不能推定为 MIT 授权。
