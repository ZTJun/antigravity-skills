# 技能来源与 ID 对照

定位本地文件时使用 `skills/<目录>/SKILL.md`。按技能声明查找时使用文件头的 `name`，保留大小写、连字符和下划线。以下列出顶层目录名与声明不一致的全部八项。嵌套技能不计入此表。

| 目录 | `name` |
| --- | --- |
| `OfficeCli` | `officecli` |
| `anysearch-skill` | `anysearch` |
| `composition-patterns` | `vercel-composition-patterns` |
| `literature_search_arxiv` | `literature-search-arxiv` |
| `literature_search_openalex` | `literature-search-openalex` |
| `react-best-practices` | `vercel-react-best-practices` |
| `remotion` | `remotion-best-practices` |
| `workflow_skill_creator` | `workflow-skill-creator` |

## MiniMax 官方技能

`minimax-skills` 从 [MiniMax-AI/skills](https://github.com/MiniMax-AI/skills/tree/main/skills) 的 `main` 同步 `minimax-docx`、`minimax-xlsx`、`pptx-generator`、`minimax-pdf`。Word 保留自身 LICENSE，其余同步仓库根 MIT 声明。每日 Sync Skills 和本地共用[来源清单](../skills_sources.json)。

用 `npm run outdated -- minimax-skills` 预览，确认目标无冲突后用 `npm run sync -- minimax-skills --apply` 写入，按[维护流程](Skill_Lifecycle.md)重建索引并检查差异。同步前在临时副本中设置四项技能为手动调用，并为 Word 的 Cli、Core 保留 .NET 8 和 10 双目标。上游调整对应字段或项目结构时须复核适配。仅同步文件，依赖安装与运行需单独审阅。

## 已定位上游，自动同步待确认

以下记录基于本仓库 `5952b6e`，同步状态以[来源清单](../skills_sources.json)为准。恢复同步前需逐项审查差异，特别是已提交的本地适配和上游已移除的旧文件，见[同步流程](Skill_Lifecycle.md)。

### remotion

`5081a55` 缩小了同步范围，`1d2e7fe` 随后移除了 `remotion-dev/skills` 的同步规则，将 `remotion-best-practices` 迁往独立工作区。旧规则从 `skills` 选取该目录，直接恢复会产生与本地 `remotion` 不同的目录名。

[上游快照](https://github.com/remotion-dev/skills/tree/2d814248b8204fd4ee081ec67a8d334f020a3b88/skills/remotion-best-practices) 包含路由入口和嵌套技能。本仓库基线保留 `SKILL.md` 和 `rules/`。重新同步前需确认旧规则文件的去留及分发许可。

## 已移除技能的历史许可

在提交 `9270ac4` 中，`theme-factory` 的许可见 `skills/theme-factory/LICENSE.txt`，`doc-coauthoring` 目录仅含 `SKILL.md`。两者均已从 Anthropic 同步名单移除。

### ui-ux-pro-max

本地更新可追溯到 `62065e1` 和 `40f9fe2`。用 `gh api` 查询 [Next Level Builder 上游快照](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/336a501bafa5d34c3d91f39b45d35636d410252b/.claude/skills/ui-ux-pro-max)，与 `git ls-tree 5952b6e:skills/ui-ux-pro-max` 对照：`SKILL.md` 和 `references/` 的 Git 对象相同；`data/`（本地 `4641f37`，上游 `430389c`）与 `scripts/`（本地 `cb0b37b`，上游 `07ba883`）均有差异。仅凭对象差异无法区分版本更新和本地适配。

该技能未配置自动同步。提交 `9270ac4` 的 `skills/ui-ux-pro-max/` 目录保留了 `LICENSE`（MIT，Copyright (c) 2024 Next Level Builder）、`data/data-provenance.json` 和 `data/google-font-licenses.json`。可用 `git show 9270ac4:skills/ui-ux-pro-max/LICENSE` 查看原文。
