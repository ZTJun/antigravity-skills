# office-workflow · DOCX 制作与多格式只读检查

从本技能目录运行。用独立、非同步、权限受限的工作目录，以下路径仅示意。脚本只创建新文件；请为每一轮使用新文件名。

## 环境

Python 3.10+ 和 lxml、.NET 10 SDK、已恢复到默认 NuGet 缓存的 DocumentFormat.OpenXml 3.5.1 及依赖。保留仓库 `archived/skills/docx/scripts/office/schemas`，单独部署时设置 `OFFICE_SCHEMAS` 指向同一架构根目录。首次 `setup` 从 DCMI 下载三个固定摘要的 XSD 到用户缓存，用本地 NuGet 缓存编译校验器。需事先获准联网；不安装系统软件。Word 预览仅限已授权的 macOS。`doctor` 检查工具路径，不弹授权框，也不保证 GUI 权限。

```bash
office() { uv run --no-project python -B "$PWD/scripts/office.py" "$@"; }
office doctor
office setup
office inspect /path/to/course.dotx
```

`setup` 仅准备本地校验工具。使用已有且能导入 `lxml` 的 Python 环境；换目录后 `uv run --no-project` 可能选到另一个解释器。校验器不启动 HTTPS 服务，不需要信任开发证书。版本更新后请重跑 `setup`。

## 演示与工作簿的只读检查

先读 [Slides](references/slides.md) 或 [Excel](references/excel.md)。网页和 Slidev 源码走浏览器验收。对标准无宏的 Office 文件使用：

```bash
office check deck.pptx
office check model.xlsx --require-filled
```

`check` 不启动应用，不刷新外链，不改写输入。返回码 0 表示静态检查未见阻断，1 表示发现问题，2 表示无法完成。`formal_checks_only` 不证明原生渲染、重算、口径或隐私合格。`--require-filled` 检查约定的 `{{字段}}`，PPTX/XLSX 仅返回残留键数量，不能发现全部非标准标记或图像里的信息。

- PPTX：`slide` 从 1 开始按演示文稿顺序计，含隐藏页；`shape` 是该页普通形状序号。筛查整页图片、编号标签和显式缩字。标签只作候选，需确认实际位置。内嵌的标准 `.xlsx` 另行检查。无法从静态文件证明字体实际加载或投影可读。
- XLSX：`sheet` 按工作簿顺序从 1 开始，`cell` 为单元格地址，`anchor` 是工作表绘图中的锚点序号。统计公式单元格，查错误值、显式断引用、简单跨表引用和空缓存。追踪常规条形、柱形、饼图的分类和值引用；复杂范围、多级分类、其他图形需在 Excel 另验。`barChart` 包括横条和竖柱；组合图按图表组计。统计结果必须与预期相符。
- 使用仓库中的 Transitional 基础 XSD 及 Microsoft 365 SDK。遇到 `NO_SCHEMA`、`UNVERIFIED_PART`、无法处理的兼容扩展、VML 或 OLE 等，保留原件并报告覆盖缺口；不能据此断言 Office 文件损坏。自定义 XML 的业务内容另验。`draft`、`fix`、`preview`、`final` 均不用于 PPTX/XLSX。

## Word 生成与检查

有模板时跳过 `template`。没有时，`style.json` 可写 `{"font":"宋体","western":"Times New Roman","size":12,"line":1.5,"indent_chars":2,"margin_mm":25.4}`，得到 A4 基础样式与 `{{Body}}` 槽。字体按要求及实际安装情况填写；复杂要求另编原生模板。

`content.json` 是控件标签或 `{{字段}}` 到字符串的映射，例如 `{"Body":"第一段。\n第二段。作者：{{Name}}"}`。真实模板按 `inspect` 中的标签逐一给出，如 `"StudentID":"{{StudentID}}"`。同一标签重复出现会一起填入。块级单段槽支持换行扩成多段。绑定只支持带命名空间的简单绝对元素路径；其他绑定和复杂内容请用原生工具。正文、页眉页脚、注释之外的非标准占位符需单独核查。

`metadata.json` 只写公开的核心属性，如 `{"title":"实验报告","subject":"测量方法"}`。保留已有扩展和自定义部件，需另查历史值。已有核心属性中的作者和最后编辑者默认改为 `{{Name}}`。身份资料不得放入这些输入。

```bash
office template style.json course.dotx
office draft course.dotx draft.docx --content content.json --metadata metadata.json
office check draft.docx
office fix draft.docx revised.docx
```

`fix` 仅针对普通中西文边界的单个 ASCII 空格，处理后人工复核。报告 `paragraph` 和 `run` 从 1 开始，`offset` 为文本节点内从 0 开始的字符位置。`check --require-filled` 将残留标记视为失败。错误返回非零，警告交由 Agent 判断。只读诊断不回显正文。

## 验收

用脱敏的待验版本执行 `preview`，`--placeholder-only` 表示调用者已确认无实名数据。默认允许 Name、Class、StudentID、Teacher、School、Author、Email；其他私人槽逐个加 `--private-field 标签`。检查输出 JSON 状态，逐页目检，确认 Office 没有修复文档。预览记录绑定原始部件和 PDF 摘要，不能代替人工判断。

```bash
office preview draft.docx review.pdf --placeholder-only > review.json
```

只有目检通过才进入最后一步。私密 JSON 由本人在仓库外准备，权限 `0600`，字段精确对应 `pending`，例如 `{"Name":"示例"}`。脚本只读取本地文件，避免在命令行传入真实字段值。

```bash
office final draft.docx result.docx --profile /private/path/profile.json --receipt review.json --pdf review.pdf --reviewed
```

交付后提醒本人打开验收。占位输入或预览变化时重新渲染。Word 制作仅支持 Transitional、无宏的 DOCX/DOTX；标准基础 XSD 检查兼容性回退视图，SDK 独立检查原始包。未知部件、复杂控件、缺失依赖都可能阻止交付。测试：`uv run --no-project python -B -m unittest discover -s tests`。
