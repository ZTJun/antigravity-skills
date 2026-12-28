# Office delivery Implementation Plan

**Goal:** 让 Agent 在制作前选对路径，在交付前找到演示与工作簿里影响理解和复核的问题。

**Architecture:** Markdown 记录制作和验收决策；Python 从包关系定位对象；.NET 对原始部件执行 SDK 检查。

**Tech Stack:** 现有 Python、lxml、.NET 10 和 Open XML SDK。

**Spec:** [设计与边界](../specs/2026-12-29-office-delivery-design.md)

## Global Constraints

禁止读入私密身份到对话、自动打开未脱敏样本或改写源文件。下列路径相对 `skills/office-workflow/`。

## Review Focus

播放顺序和文件编号不一致；标题样式与正文混比；图表只有缓存；公式值陈旧；不支持的包被当作已验收。

## 实施

1. 在 `tests/test_review.py` 构造乱序演示、断引用、浮动图表与空缓存案例；确认缺少检查器时失败。
2. 在 `scripts/checks.py`、`scripts/Validator/Program.cs` 扩展格式分派。用 `scripts/review.py` 做只读诊断，`scripts/office.py check` 返回结构化结果。用错扩展名和损坏部件确认失败关闭。
3. 在 `SKILL.md` 分流，`references/slides.md`、`references/excel.md` 分别给出大纲、强制检查、Warning 和重测示例。更新 README 与索引，只暂存对应入口。
4. 运行 `uv run --no-project python -B -m unittest discover -s tests`，用公开样例及匿名新建图表检查实际结果。独立分支运行仓库测试并检查推送差集。
