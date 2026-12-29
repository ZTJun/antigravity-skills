# 在 Devin 中接入 AnySearch

需要让客户端直接调用搜索工具时，可使用[本地服务](../../scripts/mcp/anysearch_mcp.py)。它通过标准输入输出与客户端通信，将查询和网址发送给 AnySearch。使用 [AnySearch 技能](../../skills/anysearch-skill/SKILL.md)时可单独按技能说明操作。

## 配置本地搜索服务

1. 确认客户端可以运行 `uv`。脚本要求 Python 3.11 或以上，`uv run` 会解析脚本内声明的依赖，首次启动可能需要下载。
2. `ANYSEARCH_API_KEY` 可选。未提供时使用限额较低的匿名模式，需要时可在[控制台](https://anysearch.com/console/api-keys)申请。优先使用客户端可继承的环境变量。
3. 在支持 `mcpServers` 的 Devin 用户配置 `~/.config/devin/mcp_config.json` 中合并以下条目，替换仓库绝对路径，保留其他服务。其他客户端请根据自身格式填写相同的启动命令和参数。

```json
{
  "mcpServers": {
    "anysearch": {
      "command": "uv",
      "args": ["run", "<仓库绝对路径>/scripts/mcp/anysearch_mcp.py"]
    }
  }
}
```

4. 重启服务并新开会话。确认可见 `anysearch_search`、`anysearch_get_sub_domains`、`anysearch_batch_search` 和 `anysearch_extract`。经授权后用公开关键词试查，确认网络和额度。垂直搜索先调用 `anysearch_get_sub_domains` 查询标签与参数。

## 配置边界与排错

两个搜索脚本都会先读取脚本真实目录下的 `scripts/mcp/.env`，再读取仓库根 `.env`。同名非空值以后读到的为准，文件值覆盖进程环境变量。轮换密钥后若未生效，检查两处是否重复配置并重启。不要提交密钥。

[根配置](../../.mcp.json)为空，[服务清单](../../mcp/manifest.json)中的条目默认禁用。清单里的 `{env:SKILLS_ROOT}` 需要客户端支持变量替换并设置仓库绝对路径。无需把整个清单复制进客户端。`npm run mcp:check` 只检查仓库文件，不启动服务或验证密钥。
