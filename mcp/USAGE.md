# MCP 服务清单

根目录 `.mcp.json` 保留空的 `mcpServers`，供 Codex 插件引用。仓库默认不启动服务，也不会修改客户端已有配置。[清单](manifest.json) 仅供手动选用。

## 两端共享搜索脚本

清单中只有两项自建脚本适合在 Droid 和 OpenCode 的本机工具目录中分别建立软链。将 `SKILLS_ROOT` 指向仓库根目录，按下表选择链接目标；也可以直接使用清单中的仓库入口。

| 服务 | 相对仓库根目录的链接目标 |
| --- | --- |
| [DeepSeek 搜索与网页读取](../docs/mcp/deepseek-search.md)（`deepseek-search`） | `scripts/mcp/deepseek_search_mcp.py` |
| [AnySearch 的 Devin 配置示例](../docs/mcp/anysearch-devin.md)（`anysearch`） | `scripts/mcp/anysearch_mcp.py` |

使用软链时，先确认目标文件存在且链接名未被占用，再让各端通过 `uv run` 调用各自的链接。两端分别保留私密配置、凭据和启用状态，不要软链整份配置或 `.env`。脚本会先解析软链，再读取脚本目录及仓库根目录的 `.env`；文件值可能覆盖两端各自的进程环境。需要隔离凭据时，请确保这两处没有同名变量。

OpenCode 显式设置 `protocol: "2026-07-28"` 前，需确认服务端支持该协议。两项搜索脚本使用 Python MCP SDK 2.x（当前固定为 2.4.1），请通过 `uv run` 加载脚本声明的依赖。旧版 SDK 1.x 服务不要强制指定该协议。使用传统 `initialize` 握手的客户端可沿用原有协商方式。详见[搜索脚本说明](../scripts/mcp/README.md)。

## 选取和配置

`version: 1` 的 `servers` 按服务名索引。`tier` 表示使用建议，`description` 说明用途，`config` 为默认关闭的模板。分级与连接协议独立：例如 Unity 使用 HTTP 连接本机编辑器。

- `recommended`：搜索脚本从客户端进程环境获取相应 API 密钥；`fetch` 由 `uvx` 运行第三方包。
- `optional`：按任务选择 GitHub、腾讯搜索或 Playwright。仅向可信的腾讯服务地址发送授权头。Playwright 使用默认浏览器，使用 Edge 时追加 `--browser` 和 `msedge` 两个参数。
- `local`：`blender` 和 `ita-matrix` 引用各自的独立工程。`unityMCP` 连接可信的本机 HTTP 端点。`cua` 和 `cua-driver` 使用应用内置程序；若 `cua-driver` 不在客户端 PATH 中，在本机配置中指定实际驱动入口，并填写宿主和套接字参数。`edge-devtools` 的第三方包模板使用运行时加入口文件；若已安装 `chrome-devtools-mcp` 命令，用它替换前两个参数，保留所需的浏览器连接选项和 `--no-usage-statistics`。

先备份客户端配置。只复制所选服务的 `config` 内容到对应服务名下，保留已有条目；同名时先逐项比对。按客户端支持的方式从环境变量解析 `{env:变量名}`，不要将实际凭据或机器路径写回仓库。检查 `npx` 和 `uvx` 会下载的包及版本，确认权限后再启用。

- 配置采用 `mcp.<服务名>` 和 `enabled` 时，初始保留 `enabled: false`，启用时改为 `true`。
- OpenCode V2 的 `mcp.servers.<服务名>` 和 Droid 的 `mcpServers.<服务名>` 使用 `disabled`。移除 `enabled` 并将其值取反：模板默认转换为 `disabled: true`，确认启用时改为 `disabled: false`。OpenCode 保留命令数组及本机工作目录、进程池设置；Droid 本地服务将数组首项写入 `command`，其余项依序写入 `args`，类型使用 `stdio`。HTTP 服务按客户端格式填写地址及鉴权信息。

重载后检查客户端服务列表，确认仅预期服务发生变化。若连接异常，先关闭新增项并恢复备份。

## 旧服务

[归档配置](../archived/mcp/servers.json) 保留 `memory` 和 `sequential-thinking` 的原启动参数。归档不包含记忆数据，不迁移或清理已有存储。若要恢复，先确认原存储位置、权限和包版本，再将所需条目合并到兼容客户端的 `mcpServers`。其他配置中独立启用的实例不受仓库归档影响。
