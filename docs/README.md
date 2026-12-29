# 技能库文档

第一次使用，先在[快速开始](../README.md#在当前项目试用)试用一个技能。已知道名称时，直接在[完整索引](../skills_index.json)中查 `path`。

## 使用与接入

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 按手上的材料选技能 | [交付目标与工具](guides/skills.md) · [目录名与声明名对照](maintenance/sources.md) |
| 在客户端安装、停用或排查技能 | [客户端路径与软链接](guides/clients.md) |
| 让助手承担特定职责或执行快捷指令 | [角色分工](guides/agents.md) · [快捷指令](guides/commands.md) |
| 选择或配置搜索服务 | [MCP 服务清单](../mcp/USAGE.md) · [Devin 接入 AnySearch](mcp/anysearch-devin.md) · [DeepSeek 搜索与读取](mcp/deepseek-search.md) · [脚本参数](../scripts/mcp/README.md) |

## Office 交付

先看 [工作流入口](../skills/office-workflow/SKILL.md) 确定任务与隐私边界。按当前工作打开一份指南：

- [报告与演示审稿](../skills/office-workflow/references/reader-review.md)：读者能否找到依据？文字给图表补充了什么？
- [演示制作](../skills/office-workflow/references/slides.md)：如何在网页、Slidev 和原生 PowerPoint 之间选择？
- [Excel 工作簿](../skills/office-workflow/references/excel.md)：修改输入后，公式与图表能否一起更新？
- [命令与依赖](../skills/office-workflow/README.md)：如何按 Word 模板制作、盘点元数据、运行静态检查？

## 维护与分发

从[贡献指南](../CONTRIBUTING.md)核对本地检查和提交范围。新增、同步、归档见[技能生命周期](maintenance/lifecycle.md)。分享前核对[第三方来源与署名](licenses/README.md)及[仓库许可](../README.md#作者与许可)。报告安全问题见[安全说明](../SECURITY.md)。

| 内容 | 存放位置 |
| --- | --- |
| 客户端读取的技能、角色和指令 | [skills/](../skills/) · [agents/](../agents/) · [commands/](../commands/)；技能自己的脚本和指南随技能目录分发。 |
| 技能编写与同步 | [模板](../template/SKILL.md) · [格式规范](../spec/Specification.md) · [来源清单](../skills_sources.json) · [维护脚本](../scripts/) |
| 可选服务 | [mcp/](../mcp/) 存放清单与启用说明，[scripts/mcp/](../scripts/mcp/) 存放实现和离线测试。 |
| 设计依据与历史计划 | [设计文档](superpowers/specs/) · [实施计划](superpowers/plans/)；操作步骤以技能目录中的现行指南为准。 |
| 历史内容 | [archived/](../archived/)；清理前先查依赖，Office 形式检查仍使用其中的 [OOXML 架构](../archived/skills/docx/scripts/office/schemas/)。 |

私人模板、实名资料、课堂原稿、渲染预览和审稿记录保存在仓库外。需要公开复现问题时，单独制作不含真实身份的最小样例。
