# 把一个技能接入客户端

只想保留当前版本，可以把 [skills/](../../skills/) 下选中的整个目录复制到客户端的技能目录。先检查同名项，避免合并或覆盖。复制后更新仓库不会改变副本。要让本地仓库的修改直接生效，可使用以下符号链接方式。

## 选择目标目录

下表是 [hub.js](../../scripts/hub.js) 的**写入位置**。客户端能否发现技能取决于版本、信任设置和实际扫描路径。项目路径相对于运行命令的目录，`-g` 切换为用户级。

| `-t` 参数 | 项目技能目录 | 用户技能目录 |
| --- | --- | --- |
| `claude`（默认） | `.claude/skills` | `~/.claude/skills` |
| `opencode` | `.opencode/skills` | `~/.config/opencode/skills` |
| `antigravity` | `.agents/skills` | `~/.gemini/antigravity/skills` |
| `gemini` | `.gemini/skills` | `~/.gemini/skills` |
| `codex` | `.codex/skills` | `~/.codex/skills` |
| `cursor` | `.cursor/skills` | `~/.cursor/skills` |
| `trae` | `.trae/skills` | `~/.trae/skills` |
| `kiro` | `.kiro/skills` | `~/.kiro/skills` |

**Codex**：按[官方技能文档](https://developers.openai.com/codex/skills/)使用 `.agents/skills` 时，传 `--path .agents`，用户级用 `--path "$HOME/.agents"`。脚本会自动追加 `skills/`。若设置了 `OPEN_AGENT_SKILLS_DIR`，它直接指定最终技能目录，优先于 `--path` 和 `-t`。

**Droid**：按 [Factory 官方说明](https://docs.factory.com/cli/configuration/skills.md)，项目级使用 `.factory/skills`，用户级使用 `~/.factory/skills`。脚本没有 `-t droid`，分别传 `--path .factory` 或 `--path "$HOME/.factory"`。Droid 也会读取 `.agents/skills`，已有共享技能无需重复链接。用 `/skills` 核对生效版本。

## 检查、启用和停用

在目标项目根目录运行。将第一行路径改为本地副本位置。若已在技能库根目录执行过 `npm link`，可以用 `oah` 代替 `node "$hub"`。

```bash
hub="$HOME/antigravity-skills/scripts/hub.js"
node "$hub" list
node "$hub" status --path .agents
node "$hub" status -g -t opencode
```

找到目标目录名并检查状态。遇到冲突先停下：脚本会保留实体文件或目录，但可能替换指向别处的同名链接。确认后只选一个目标：

```bash
# Codex 项目示例
node "$hub" enable systematic-debugging --path .agents
node "$hub" status --path .agents
```

```bash
# OpenCode 用户级示例
node "$hub" enable systematic-debugging -g -t opencode
node "$hub" status -g -t opencode
```

`status` 仅检查链接。新开会话，按 [SKILL.md 声明名](../maintenance/sources.md)检查客户端技能列表。若缺失，检查项目根目录、链接目标、客户端对符号链接的支持和同名插件。若不支持链接，可换用完整目录副本。

符号链接双向生效。第三方工具若会自动更新客户端里的技能文件，也可能写回仓库。保留本地修改时先核对链接目标和工具的更新设置；例如调用 OfficeCLI 前设置 `OFFICECLI_SKIP_UPDATE=1`。

停用时在原目录把 `enable` 换成 `disable`，保留名称和目标参数。请在移动仓库或归档技能**之前**停用。源文件已移走时，先手动核对残留链接指向，避免误动其他来源的同名项。不要提交指向个人目录的绝对链接。
