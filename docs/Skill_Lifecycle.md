# 技能生命周期与检视流程

> 本仓库 `skills/` 是技能的**单一数据源**，各客户端通过符号链接接入（见 [Symlink_Maintenance.md](Symlink_Maintenance.md)）。
> 本文档记录新增 / 归档（退休）/ 删除技能的完整流程，以及如何检视仓库与链接状态。
> 路径约定：`<repo>` 表示本仓库根目录，`~` 表示用户主目录。

---

## 新增技能

### 来自上游仓库（推荐）

1. **拷贝 payload**：浅克隆上游，把技能目录复制为 `<repo>/skills/<name>/`。`name` 必须与 SKILL.md 的 `name` 字段一致（spec/Specification.md）。
   ```bash
   git clone --depth 1 <repo_url> /tmp/x
   rsync -a --exclude '.DS_Store' /tmp/x/<path-to-payload>/ <repo>/skills/<name>/
   ```
2. **登记来源**：在 `skills_sources.json` 追加条目，之后 `bash scripts/sync_skills.sh <name>`（或 `oah sync <name>`）可拉取更新：
   ```json
   {
     "name": "<name>",
     "repo_url": "https://github.com/<org>/<repo>.git",
     "branch": "main",
     "copy_rules": [{ "source": "<payload-path>", "dest": "skills/<name>", "exclude": [".DS_Store"] }]
   }
   ```
   - `source` 相对上游仓库根；单技能仓库用 `"."`。
   - `exclude` 常见项：`.git`、`.github`、`.gitignore`、`.DS_Store`。
   - 源级字段 `enabled` 默认 `true`。设为 `false` 会暂停抓取，包括按名称手动同步；不会归档技能或移除现有链接。确认原仓库重新公开或有可信迁移地址后，再恢复开关。
   - 对包含大型无关资源的仓库可设 `sparse_checkout: true`。此时每条规则必须给出具体 `source`，不能是 `.`。首次检出前按这些路径限制工作树，例如 SenseNova 只取报告技能及根 `LICENSE`，不下载 `examples/` 的 LFS 文件。
3. **重建索引**：`uv run --no-project python scripts/update_skills_index.py`（扫描 `skills/` 生成 `skills_index.json`；支持 YAML 块标量 description）。
4. **更新文档**：同步 README 的计数、分类及上游源表，[技能目录](Skill_Guidelines.md)和[客户端链接统计](Symlink_Maintenance.md)。
5. **补链**：`ln -s <repo>/skills/<name> ~/.agents/skills/<name>`（其他目标目录见符号链接文档）。
6. **验证**：name 与目录名一致、无 `.DS_Store`/本地路径泄漏、SKILL.md frontmatter 完整。

### 本地原创

用 `template/` 目录起步，格式遵循 `spec/Specification.md`，然后走上面 3–6 步（无需登记 sources）。

## 归档（退休）技能

不删除、移入 `archived/skills/`——不建链接、不进索引，可随时复活：

```bash
cd <repo>
git mv skills/<name> archived/skills/<name>
```

配套动作：

1. **停用活跃同步**：从 `skills_sources.json` 中移除所有写入该活跃目录的规则或 `include` 项。默认只保留快照；若需持续同步归档，单独配置目标为 `archived/skills` 的规则。空的 `include` 会报配置错误；省略该字段才会复制整个源目录。
2. **摘除链接**：核对[各客户端目录](Symlink_Maintenance.md)，只把原本指向该活跃目录的符号链接 `mv` 到 `~/.trash/` 下各自的子目录，不动同名实体目录或其他来源的链接。
3. 按新增步骤重建索引并更新文档。确认归档项不再出现在 `oah list --skills` 中，且模板、脚本和许可仍可由 Git 跟踪。

> 注意：sync 是 `rsync -a` **不带 `--delete`**，上游删除不会自动清本地，但摘了 include 后技能只会停在原地，需要时手动归档。

## 自动同步 PR

`.github/workflows/sync-skills.yml` 只在定时或手动触发时运行。它不会直接写入 `main`，而是把成功的上游变化放到 `automation/skill-sync` 分支并创建或更新 PR。

- **查看结果**：运行页 Summary 显示已检查（不等于有更新）、主动跳过、临时告警和错误，以及索引和 PR 步骤的状态。源报告放在 runner 临时目录，作为 PR 正文，不会单独触发提交。
- **跳过与告警**：4 个 SeaWork-Labs 来源暂停抓取。个别启用源出现 DNS、连接超时、HTTP 429 或 5xx 等临时错误，保留其旧版，其他成功源仍可生成 PR。
- **阻止发布**：若本次尝试的源全部不可用、配置或复制规则有误、分支不存在、授权失败、文件复制或索引重建失败，不提交候选变更。PR 创建或更新失败也会使工作流失败。
- **变更范围**：只比较并提交 `skills/`、`archived/skills/` 和 `skills_index.json`。无差异时不创建 PR。合并前检查变更内容、告警和第三方许可。
- **权限**：仓库默认工作流权限使用只读。保持 Actions 的“允许 GitHub Actions 创建和批准拉取请求”开关开启，仅同步任务声明 `contents: write` 和 `pull-requests: write`，不自动批准 PR。

本地复现时，在干净工作区执行 `SYNC_SUMMARY_FILE=/tmp/skill-sync-report.md bash scripts/sync_skills.sh`，再按新增步骤重建索引。只测试同步逻辑可运行 `bash scripts/test_skill_sync_pr.sh`，测试使用隔离的本地上游，不向 GitHub 写入。

## 恢复归档技能

1. 在[归档目录](../archived/skills/)核对技能、依赖和许可。只查资料时直接阅读即可，无需恢复。
2. 确认 `skills/<name>` 没有同名项，再把 `archived/skills/<name>` 移回 `skills/<name>`。若只在某个项目使用，也可将副本放在该项目的技能目录，保持全局归档不变。
3. 如需跟进上游，把目录名加回原来源的活跃 `include`，并移除它的归档同步项。例如 `react-native-skills` 属于 `vercel-labs/agent-skills`，`canvas-design` 属于 `anthropics-skills`，Agent 设计和评测模块属于 `context-engineering`。
4. 重建索引，按需补回链接并更新文档。检查目录、索引和客户端都只出现一次；注册名以 `SKILL.md` 的 `name` 为准。

## 删除技能

优先归档。确需删除：`mv` 到 `~/.trash/`（勿直接 `rm`），然后摘 sources、重建索引、清链接、更新 README。

## 检视仓库与链接

```bash
# 活跃技能数（应与 index、README 计数一致）
ls <repo>/skills | wc -l
uv run --no-project python -c "import json; print(len(json.load(open('<repo>/skills_index.json'))))"

# 死链扫描（所有链接目标）
for d in ~/.agents/skills ~/.claude/skills ~/.config/opencode/skills ~/.zcode/skills; do
  find "$d" -maxdepth 1 -type l ! -exec test -e {} \; -print 2>/dev/null
done

# 全量补链（幂等，可重复跑）
for d in <repo>/skills/*/; do
  name=$(basename "$d"); ln -sfn "$(cd "$d" && pwd)" ~/.agents/skills/"$name"
done
```

死链 `mv` 到 `~/.trash/`。`archived/skills/` 下不链接任何客户端。

## 常见坑

- **目录名 ≠ name 字段**：skill 不会被识别。
- **Finder 副本污染**：手动复制目录会产生 `xxx 2.md` / `xxx 2/` 副本，提交前 `find skills -name '* 2*'` 清一遍。
- **重复触发**：同功能 skill 并存会争夺触发（如新旧两套 office skill），保留一套、其余归档。
- **JIT 依赖**：skill 首次调用可能跑 setup（下载运行时/字体），装 skill 时注意其 setup 脚本行为。

## 已知初始化问题（2026-11-10 验证）

- **pdfkit-py `setup.sh`**：`_find_python` 取 PATH 第一个 `python3`——若解析到 uv 托管的 Python（`~/.local/bin/python3`），`venv` 会因缺 ensurepip 失败。修复：`PATH="/opt/homebrew/bin:$PATH" bash scripts/setup.sh`。homebrew Python 3.15 可正常建 venv。
- **minimax-docx 验证测试**：CLI 目标框架 net8.0，仅装 .NET 10 时 `dotnet run` 报框架缺失。修复：`DOTNET_ROLL_FORWARD=LatestMajor`（或装 .NET 8 运行时）。已验证 `create` 可正常产 docx。
- **minimax-xlsx**：无独立运行时，`uv run --with pandas --with openpyxl` 即可。
- **pptx-generator**：需 `pptxgenjs`（npm 全局）+ `markitdown`（`uv run --with markitdown`）。
- **minimax-docx `triggers` 字段**：上游 SKILL.md 把 `triggers` 误用为关键词列表，但 Devin 只认 `user`/`model` 枚举——非法值导致技能完全不可见。`scripts/sync_skills.sh` 末尾会调用 `scripts/fix_skill_frontmatter.py` 自动剔除非法 `triggers`，上游回灌后无需手动处理。
