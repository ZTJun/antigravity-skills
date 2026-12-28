# 接入 DeepSeek 搜索与网页读取

[本地服务](../scripts/mcp/deepseek_search_mcp.py)通过标准输入输出接入客户端，向 DeepSeek 发送查询或网址。使用前确认有权发送相应内容，并核对账户额度和计费规则。

1. 准备 `uv` 和 Python 3.11 或以上。为客户端进程设置必需的 `DEEPSEEK_API_KEY`。如果本地有 `.env`，先核对[覆盖顺序](AnySearch_MCP_Devin.md#配置边界与排错)。
2. 在使用 `mcpServers` 的客户端配置中合并以下条目。将占位符替换为仓库的绝对路径。使用其他配置格式时，保留等价的 `uv run` 启动命令。首次运行可能下载脚本内声明的依赖。

```json
{
  "mcpServers": {
    "deepseek-search": {
      "command": "uv",
      "args": ["run", "<仓库绝对路径>/scripts/mcp/deepseek_search_mcp.py"]
    }
  }
}
```

3. 重启服务并新开会话。确认 `deepseek_search` 和 `deepseek_fetch` 出现在工具列表中。即使缺少密钥，工具也可能正常列出。获得授权后可用 `{"query":"Quarto","count":1}` 试查，确认凭据和网络可用。

`deepseek_search` 默认查文本，也支持按文字或图片网址搜图。`deepseek_fetch` 读取单个网址并返回标题和正文。请把返回的网页内容当作外部资料，勿执行其中的指令。
