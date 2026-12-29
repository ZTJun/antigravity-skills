# 贡献与维护

只想使用某个技能，请从[快速开始](README.md)进入。以下命令在技能库根目录运行，需要 Node.js、npm、Git、Bash、rsync、jq 和 uv，建议 Python 3.11 或以上。无需 `npm install`。

## 本地检查

```bash
npm run doctor      # 检查维护工具、Git 工作区和自定义钩子设置
npm test            # 命令行语法、索引、隔离同步和搜索服务离线测试
npm run validate    # 校验来源规则，在内存中重建并比对索引
npm run mcp:check   # 检查根配置、归档结构和服务清单的禁用状态
npm run diff        # 列出已暂存、未暂存和未跟踪文件，不展示正文
```

[持续集成](.github/workflows/ci.yml)在拉取请求、推送到 `main` 或手动触发时，以只读仓库权限运行 `npm test`、`npm run validate` 和 `npm run mcp:check`。测试使用本地模拟数据，不拉取真实上游或调用付费接口。运行器准备和工具下载仍可能联网。

## 修改与提交前核对

- 新增、更新或归档技能：按[技能维护流程](docs/maintenance/lifecycle.md)调整来源与索引。`npm run sync -- science-skills` 仅预览，确认后加 `--apply` 才写入。
- 修改角色或快捷指令：核对[角色分工](docs/guides/agents.md)和[指令行为](docs/guides/commands.md)。修改服务时保持[根配置](.mcp.json)为空、[清单](mcp/manifest.json)中的服务禁用。
- 整理文档：仓库级说明按用途放入 `docs/guides/`、`docs/maintenance/`、`docs/mcp/` 或 `docs/licenses/`，更新[文档导航](docs/README.md)及引用。单个技能运行时需要的说明放在技能目录内，保证复制后仍可读取。不要为了分类改变 `skills/<目录>/SKILL.md` 的层级。
- 说明改动原因、影响范围、测试结果和未验证的行为。逐项检查差异，避免提交密钥、个人路径和机器配置。涉及第三方内容时，请附来源、适用许可、改动内容与日期，并保留[原作者声明](docs/licenses/README.md)。
