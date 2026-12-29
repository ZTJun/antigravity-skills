# MiniMax 官方同步与 Office 诊断 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 接入四个官方技能，自动发现公式漏扫和无界面字体替换。

**Architecture:** 复用现有同步链路，在临时目录内做兼容处理。Office CLI 分别提供脱敏工作簿交叉检查与按需字体实测。

**Tech Stack:** Python 3.10+、uv、Git、rsync、GitHub Actions、LibreOffice、Poppler。

**Spec:** [官方同步与 Office 诊断](../specs/2026-12-29-minimax-office-design.md)

## Global Constraints

不提交、推送、安装软件或改动私人样本。保留本地未提交内容。同步测试使用固定样本，禁止运行候选上游代码。

## Review Focus

- 上游字段改变、授权文件缺失、执行位变化和本地冲突。
- 同步两次保持一致，索引只产生预期差异。
- 比较实际工作表集合，区分图表页、空表与共享公式从属单元格。
- 检查器失败或返回原文时不泄露业务数据。
- 字体工具缺失或返回成功却无 PDF 时不能报告通过。

### Task 1: 来源和兼容性

- [x] `scripts/test_skill_sync_pr.sh` 先断言只有 `pdfkit-py` 仍禁用；用隔离样本验证四目录、许可、调用字段、双目标、执行位、冲突和重复同步。运行 `bash scripts/test_skill_sync_pr.sh` 确认失败。
- [x] 在 `skills_sources.json` 绑定 `minimax-skills`，在 `scripts/sync_skills.py` 临时载荷比对前处理兼容性。预览、核对并导入 `skills/` 下四个目录，核对 `skills_index.json`，在 `docs/guides/skills.md` 说明 PDF 隐私边界。
- [x] 重跑同步测试与 `npm run outdated -- minimax-skills`，预期无额外变更。

### Task 2: Excel 扫描覆盖

- [x] 在 `skills/office-workflow/tests/test_review.py` 验证相对与绝对路径、共享公式、图表页、空表、漏扫、检查器异常及输出脱敏。先跑 `uv run --no-project python -B -m unittest discover -s skills/office-workflow/tests` 确认新用例失败。
- [x] `scripts/office.py` 的 `check --formula-check` 对脱敏 XLSX 调用已审阅的官方检查器；`scripts/review.py` 提供可比计数。输出差异与阻断状态。更新 `references/excel.md`，重跑用例。

### Task 3: 字体和本机环境

- [x] 验证临时字体链接、两种调用路径和 OfficeCLI 新 shell 行为，记录项目知识。
- [x] 在 `skills/office-workflow/tests/test_workflow.py` 新增工具缺失、转换无产物和字体替换测试，先确认失败。实现 `office.py doctor --fonts`，使用独立配置与合成文档，按需传递子进程环境。精简 `README.md` 和 `SKILL.md`。
- [x] 运行字体实测、Office 全套测试、`npm test`、`npm run validate`、`npm run mcp:check` 和定向 `git diff --check`。检查新文件清单和隐私边界。
