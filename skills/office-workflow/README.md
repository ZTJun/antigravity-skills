# office-workflow · DOCX 第一版

从本技能目录运行。用独立、非同步、权限受限的工作目录，以下路径仅示意。脚本只创建新文件；请为每一轮使用新文件名。

## 环境

Python 3.10+ 和 lxml、.NET 10 SDK、已恢复到默认 NuGet 缓存的 DocumentFormat.OpenXml 3.5.1 及依赖。保留仓库 `archived/skills/docx/scripts/office/schemas`，单独部署时设置 `OFFICE_SCHEMAS` 指向同一架构根目录。首次 `setup` 从 DCMI 下载三个固定摘要的 XSD 到用户缓存，用本地 NuGet 缓存编译校验器。需事先获准联网；不安装系统软件。Word 预览仅限已授权的 macOS。`doctor` 检查工具路径，不弹授权框，也不保证 GUI 权限。

```bash
office() { uv run --no-project python -B "$PWD/scripts/office.py" "$@"; }
office doctor
office setup
office inspect /path/to/course.dotx
```

## 生成与检查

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

交付后提醒本人打开验收。输入或预览变化时重新渲染。当前版本仅支持 Transitional、无宏的 DOCX/DOTX；标准基础 XSD 检查兼容性回退视图，SDK 独立检查原始包。自定义 XML 的业务架构须由提供者另验。未知部件、复杂控件、缺失依赖都可能阻止交付。测试：`uv run --no-project python -B -m unittest discover -s tests`。
