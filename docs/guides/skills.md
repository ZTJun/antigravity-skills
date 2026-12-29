# 按交付成果选择技能

在[技能索引](../../skills_index.json)里搜索文件格式或任务关键词，按 `path` 打开对应目录。先读 `SKILL.md` 的 `description`，再核对输入、输出、依赖和权限。链接命令使用目录名，客户端可能按声明名展示，见[名称对照](../maintenance/sources.md)。

## 报告、图表和演示

有院校模板、交付规范或需要审稿时，从 [office-workflow](../../skills/office-workflow/SKILL.md) 开始。按[编辑与冷读指南](../../skills/office-workflow/references/reader-review.md)检查论证和图文配合，再按交付格式选制作工具。只需具体操作时，可以直接使用下表中的技能。

| 交付目标 | 技能 | 使用前确认 |
| --- | --- | --- |
| 按 Word 模板制作报告 | [office-workflow CLI](../../skills/office-workflow/README.md)、[minimax-docx](../../skills/minimax-docx/SKILL.md) | 核对模板、内容控件、字体与脱敏边界。 |
| 检查工作簿、修改公式或图表 | [minimax-xlsx](../../skills/minimax-xlsx/SKILL.md)、[OfficeCli](../../skills/OfficeCli/SKILL.md) | 在副本上检查[公式与图表联动](../../skills/office-workflow/references/excel.md)。 |
| 在 PowerPoint 里逐项编辑 | [pptx-generator](../../skills/pptx-generator/SKILL.md) | 提供模板并指明哪些文字、表格和形状需要编辑。 |
| 独立制作 PDF、重排或填表 | [minimax-pdf](../../skills/minimax-pdf/SKILL.md) | 部分脚本缺依赖时会自动安装，封面可能联网加载字体。先核准环境与网络权限。字段盘点会输出已有值，只对脱敏副本操作；实名填充留在本地，交由本人验收。 |
| 演示代码和交互示例 | [slidev](../../skills/slidev/SKILL.md) | 可编辑 Markdown 和 Vue 源文件。普通 PPTX 导出为图片；[可编辑导出](../../skills/slidev/references/core-exporting.md)也可能局部降级。 |
| 浏览器直接播放幻灯片 | [frontend-slides](../../skills/frontend-slides/SKILL.md) | 离线播放前检查字体和媒体。 |
| 把 Markdown 报告重组为中文专题页 | [sn-md-to-html-report](../../skills/sn-md-to-html-report/SKILL.md) | 允许调整原文顺序和结构。 |
| 反复构建技术报告、文章或网站 | [quarto-authoring](../../skills/quarto-authoring/SKILL.md) | 使用 `.qmd` 和 [Quarto CLI](https://quarto.org/docs/download/)。 |
| 修改数据后重新导出 SVG 信息图 | [infographic-creator](../../skills/infographic-creator/SKILL.md) | 离线交付前检查外部脚本和字体。 |

## 写作、长对话和交接

- 要把助手的结论转给其他人，用 [reader-anchored-writing](../../skills/reader-anchored-writing/SKILL.md)。已有中文成稿需要检查套话，用 [lieflat-less-ai-tone](../../skills/lieflat-less-ai-tone/SKILL.md)，注意[非商业限制](../licenses/README.md)。
- 要缩短当前对话，用 [context-compression](../../skills/context-compression/SKILL.md)。要把大段输出和进度留给下次会话，用 [filesystem-context](../../skills/filesystem-context/SKILL.md)。定时执行仍需客户端支持。
- 运行部分上下文技能的示例脚本时需要 Python 3.10 或以上，例如[压缩评估脚本](../../skills/context-compression/scripts/compression_evaluator.py)。
- 用 [planning-with-files](../../skills/planning-with-files/SKILL.md) 跟踪多步任务时，只有获准的 `verify-plan.py check` 才会启动指定命令。它默认只传入有限的环境变量，仍以调用者权限运行。不可信代码需要另行隔离，详见[验证说明](../../skills/planning-with-files/verification.md)。
- 只想参考写法，可直接读[归档的周报模板](../../archived/skills/internal-comms/examples/3p-updates.md)，无需恢复技能。

选好后按[客户端指南](clients.md)接入。要编写新技能，见[贡献指南](../../CONTRIBUTING.md)。
