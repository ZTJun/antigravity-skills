# 新增、同步和归档技能

在仓库根目录操作。先按[贡献指南](../../CONTRIBUTING.md)检查工具和工作区。同步与索引重建是两个步骤；重建会覆盖 [skills_index.json](../../skills_index.json)，请先检查本地修改。

## 预览和应用上游更新

从[来源清单](../../skills_sources.json)选择 `name`。一个来源可能包含多个技能，省略源名会处理所有启用的来源。下列两条命令任选一条，都会联网拉取临时快照，只列出新增或不同的文件：

```bash
npm run outdated -- science-skills
npm run sync -- science-skills
```

检查上游改动和许可后，显式写入。应用时会重新获取上游；如果目标文件有未提交的本地修改，该来源会报错，其他来源仍可继续。已提交的定制可能被覆盖，上游移除的文件会留在本地。操作不会自动提交。

```bash
npm run sync -- science-skills --apply
```

已配置 `oah` 时，`oah sync science-skills` 也默认预览，写入需加 `--apply`。注意：[底层脚本](../../scripts/sync_skills.sh)供自动同步使用，**默认写入**，预览要用 `bash scripts/sync_skills.sh science-skills --preview`。启用本地 [post-merge](../../.githooks/post-merge) 后只显示提示。

## 重建索引并检查

```bash
uv run --no-project python -B scripts/update_skills_index.py
npm run validate
npm run diff
```

查看文件内容差异，确认索引只包含活跃技能。同步过程中如有错误，检查是否已有其他来源写入。提交前完成[离线检查](../../CONTRIBUTING.md#本地检查)。

## 新增技能

1. 原创技能参考[模板](../../template/SKILL.md)和[格式规范](../../spec/Specification.md)，在 `skills/<目录>/SKILL.md` 写明 `name`、`description`、输入输出和依赖。新技能尽量让目录名和声明名一致，已有例外见[名称对照](sources.md)。
2. 引入第三方技能时核查许可、脚本和资源。需要跟进上游才登记来源：使用唯一 `name`、`repo_url`、`branch` 和 `copy_rules`，每条规则用 `source` 指定上游路径，用 `dest` 指定本地目标。按需单独复制根许可和声明。
3. `include` 只选指定子项，留空数组会报错，省略则复制整个来源路径。`exclude` 排除无关文件。`sparse_checkout: true` 要求每条 `source` 都有具体路径。`enabled: false` 暂停整个源，按名称同步也会跳过。
4. 按需预览并应用，重建索引，核对[客户端发现结果](../guides/clients.md)。无需在文档中维护总数或完整列表。

## 归档技能

先停用指向当前目录的客户端链接，再把完整目录移至 [archived/skills/](../../archived/skills/)。移除写回活跃目录的规则或 `include` 项。要保留快照就停止同步；要继续更新则单独配置归档路径。重建索引，确认 `node scripts/hub.js list` 不再列出该技能。

## 恢复归档技能

检查依赖、许可和同名目录，将归档目录移回 `skills/`。按需恢复活跃复制规则，并移除对应的归档规则。重建索引，再按需启用链接。

## 自动同步 PR

[同步工作流](../../.github/workflows/sync-skills.yml)每天 UTC 00:00 计划运行，也可在 Actions 中选择 `main` 手动触发。任务只在 `main` 上运行。有差异时从 `automation/skill-sync` 向 `main` 创建或更新拉取请求，不自动合并。仓库需允许 Actions 创建拉取请求；同步任务申请内容和拉取请求写权限。

- 运行摘要列出已检查、暂停、临时告警和错误。已检查不代表有更新。个别源超时或限流时保留其旧版，其余成功来源仍可提交更新。
- 全部尝试的来源均不可用、配置错误、复制或索引失败时，不生成候选更新。创建或更新拉取请求失败也会使工作流失败。
- 仅提交 `skills/`、`archived/skills/` 和 `skills_index.json`。合并前审查脚本、授权和差异，并确认[离线检查](../../.github/workflows/ci.yml)结果。若机器人创建的拉取请求未触发检查，可手动选择同步分支运行 CI。
