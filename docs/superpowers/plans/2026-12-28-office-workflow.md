# office-workflow Implementation Plan

**Goal:** 让 Agent 按真实 DOTX 生成、检查并交付可编辑 DOCX。

**Architecture:** Python 管理输入、XML 和 JSON，.NET 检查包语义，Word 只处理占位副本。

**Tech Stack:** Python 3.10+、lxml、.NET 10、Open XML SDK、macOS Word。

**Spec:** [设计约束](../specs/2026-12-28-office-workflow-design.md)

## Global Constraints

禁止写回原件、提交个人样本、上传私密值或在填入身份后自动渲染。仅处理 Transitional DOCX/DOTX。

## Review Focus

重复绑定、拆分占位符、代码中的引号、缺失部件、未经目检的文件分别用合成用例验证。测试位于 `skills/office-workflow/tests/`。

## 执行顺序

- [x] 在 `scripts/` 验证模板盘点、数据绑定和占位符，再检查两个本机模板的结构差异。
- [x] 对文本、包关系、XSD 与 SDK 添加反例，确认失败时无成品。用匿名合成样本验证 Word 渲染与人工确认边界。
- [x] 在 `SKILL.md` 固化交付顺序、失败恢复和可选检查，更新索引并运行仓库测试。
