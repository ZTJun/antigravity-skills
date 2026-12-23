# 🧩 Modular Skills Specification & Directory (Skill Guidelines)

This guide describes the design standards, trigger rules, and catalog of the modular **Skills** stored in [skills/](../skills/).

---

## 📂 Naming & Structure

Every skill is defined as a self-contained directory under [skills/](../skills/), structured as follows:
```
skills/skill-name/
├── SKILL.md      # Core prompt template and metadata (Required)
├── scripts/      # Execution scripts, CLI helpers (Optional)
├── examples/     # Code patterns and usage mockups (Optional)
└── resources/    # Supporting templates, schemas, and static data (Optional)
```

---

## ⚙️ Trigger Rules & Frontmatter Format

Each `SKILL.md` file must start with a YAML Frontmatter block. This metadata is parsed by host AI agents (like Claude Code) to decide when to automatically trigger and load the skill:

```yaml
---
name: skill-name-using-hyphens
description: Use when [describe precise triggering conditions, developer symptoms, or errors]. Keep under 500 characters.
---
```

### Prompt Structure of `SKILL.md`
To maintain consistency, a skill prompt should follow this standard Markdown structure:
1.  **Overview**: A 1-2 sentence description of the core principle and insight.
2.  **When to Use (Triggers)**: Specific symptoms (errors, behaviors) and contexts where this skill applies.
3.  **When NOT to Use**: Clear boundaries showing when to skip this skill and defer to others.
4.  **Core Pattern**: Before (Anti-pattern) and After (Best Practice) code blocks illustrating the correct implementation.
5.  **Step-by-Step Workflow**: Actionable, numbered instructions guiding the agent to complete the task.

---

## 🚀 Skills Catalog

These 63 active entries use the directory IDs from [skills_index.json](../skills_index.json). Where the client uses a different skill name, the entry also gives the `name` declared in `SKILL.md`. The [archive](../archived/skills/) is for reference only. See [how to restore a skill](Skill_Lifecycle.md#恢复归档技能).

### 🎨 Creative & Design
These skills focus on visual expression, UI/UX design, and artistic creation.
*   **`@[json-canvas]`**: Create and edit JSON Canvas files (`.canvas`) with nodes, edges, and groups.
*   **`@[frontend-design]`**: Create high-quality, production-grade frontend interfaces and Web components.
*   **`@[ui-ux-pro-max]`**: Professional UI/UX design intelligence, providing design schemes for colors, layouts, and typography.
*   **`@[theme-factory]`**: Generate matching themes for documents, slides, HTML, etc.
*   **`@[remotion]`** (`remotion-best-practices`): Create and render videos with React and Remotion.
*   **`@[web-design-guidelines]`**: Review UI code for Web Interface Guidelines compliance.
*   **`@[infographic-creator]`**: Create structured AntV infographics with HTML preview and SVG export.
*   **`@[baoyu-diagram]`**: Generate structured diagrams from content.
*   **`@[baoyu-image-gen]`**: Generate images from prompts and references using a choice of providers.

### 📢 Writing & Presentations
*   **`@[reader-anchored-writing]`**: Reorganise an assistant's report around the reader's questions, without assuming access to the original conversation.
*   **`@[lieflat-less-ai-tone]`**: Review Chinese prose for formulaic phrasing and revise the agreed passages.
*   **`@[slidev]`**: Build technical presentations from Markdown and Vue, with code highlighting and interactive slides.
*   **`@[frontend-slides]`**: Create standalone HTML presentations or convert PowerPoint decks to browser-based slides.

### 🛠️ Development & Engineering
These skills cover the full lifecycle of coding, testing, debugging, and code review.
*   **`@[composition-patterns]`** (`vercel-composition-patterns`): Compose reusable React components.
*   **`@[react-best-practices]`** (`vercel-react-best-practices`): Apply Vercel's React and Next.js performance guidance.
*   **`@[supabase-postgres-best-practices]`**: Design PostgreSQL schemas, migrations, indexes and row-level security policies, and diagnose slow queries on any PostgreSQL deployment.
*   **`@[test-driven-development]`**: Test-Driven Development (TDD) - write tests before implementation code.
*   **`@[systematic-debugging]`**: Systematic debugging for resolving bugs, test failures, or abnormal behaviors.
*   **`@[webapp-testing]`**: Use Playwright for interactive testing and verification of local web applications.
*   **`@[receiving-code-review]`**: Handle code review feedback using technical verification rather than blind modification.
*   **`@[requesting-code-review]`**: Proactively initiate code reviews to verify code quality before merging.
*   **`@[finishing-a-development-branch]`**: Guide the finalization of a development branch (merges, PRs, cleanups).
*   **`@[subagent-driven-development]`**: Coordinate multiple sub-agents to perform independent development tasks in parallel.
*   **`@[baoyu-electron-extract]`**: Extracts resources and source code from installed Electron apps.

### 📄 Documentation & Office
These skills are used for handling professional documents and office needs in various formats.
*   **`@[doc-coauthoring]`**: Guide users through collaborative writing of structured documents (proposals, tech specs).
*   **`@[OfficeCli]`** (`officecli`): Inspect and edit Word, Excel and PowerPoint documents with the OfficeCLI command line.
*   **`@[defuddle]`**: Extract clean markdown content from web pages using Defuddle CLI, removing clutter and navigation.
*   **`@[minimax-docx]`**: Create, edit, and format DOCX via OpenXML SDK (.NET) with XSD validation (OOXML-compliant WordprocessingML).
*   **`@[minimax-xlsx]`**: Create, read, analyze, edit, and validate Excel spreadsheets with zero format loss.
*   **`@[pptx-generator]`**: Generate, edit, and read PowerPoint presentations via PptxGenJS and XML workflows.
*   **`@[pdfkit-py]`**: Pure-Python PDF toolkit (~50 commands) covering reading, editing, conversion, forms, encryption, OCR — PyMuPDF backend with CJK support.
*   **`@[quarto-authoring]`**: Author Quarto reports, articles, websites and presentations in `.qmd` files.
*   **`@[notebooklm]`**: Query sources in authorised Google NotebookLM notebooks using browser automation. Requires a signed-in browser session.
*   **`@[baoyu-youtube-transcript]`**: Fetch and process YouTube video transcripts.
*   **`@[baoyu-url-to-markdown]`**: Convert web page content to clean Markdown.
*   **`@[baoyu-format-markdown]`**: Format and clean up Markdown files.
*   **`@[sn-md-to-html-report]`**: Turn a Markdown report into a self-contained HTML feature page.
*   **`@[baoyu-translate]`**: High-quality translation for articles and content.
*   **`@[baoyu-danger-gemini-web]`**: Web automation or scraping using Gemini (experimental).
*   **`@[baoyu-danger-x-to-markdown]`**: Convert X (Twitter) threads to Markdown.
*   **`@[baoyu-wechat-summary]`**: Summarize WeChat group chat highlights and topics into structured digests.

### Research & Search
*   **`@[anysearch-skill]`** (`anysearch`): Search the web or a specific domain, run batched searches and extract web content.
*   **`@[literature_search_arxiv]`** (`literature-search-arxiv`): Find preprints and retrieve paper metadata and full text from arXiv.
*   **`@[literature_search_openalex]`** (`literature-search-openalex`): Search scholarly works and resolve authors, institutions and DOIs in OpenAlex.
*   **`@[pymol]`**: Inspect, compare and render molecular structures in PyMOL.
*   **`@[uv]`**: Check the availability of the uv Python package manager for dependent workflows.
*   **`@[workflow_skill_creator]`** (`workflow-skill-creator`): Turn a completed workflow into a reusable skill.
*   **`@[flight-expert]`**: Compare airfares and itinerary constraints with ITA Matrix.

### 📅 Planning & Workflow
These skills help optimize workflows, task planning, and execution efficiency.
*   **`@[brainstorming]`**: Brainstorm before starting any work to clarify requirements and design.
*   **`@[writing-plans]`**: Write detailed execution plans (Specs) for complex multi-step tasks.
*   **`@[planning-with-files]`**: A file-based planning system (Manus-style) suitable for complex tasks.
*   **`@[executing-plans]`**: Execute existing implementation plans with checkpoints and review mechanisms.
*   **`@[using-git-worktrees]`**: Create isolated Git worktrees for parallel development or task switching.
*   **`@[verification-before-completion]`**: Run verification commands to ensure concrete evidence before completing tasks.
*   **`@[using-superpowers]`**: Guide users to discover and use these advanced skills.

### 🧠 Core Cognition & Context
These four skills guide context management. They do not schedule runs or keep sessions alive. Related modules mentioned in upstream reading lists may be [archived](../archived/skills/) rather than installed.
*   **`@[memory-systems]`**: Design persistent retrieval and entity tracking across sessions.
*   **`@[context-optimization]`**: Budget the context window and select which evidence to retrieve.
*   **`@[context-compression]`**: Summarise long sessions while retaining decisions, risks and next steps.
*   **`@[filesystem-context]`**: Store large outputs and handoff notes in files for later retrieval.

### 🧩 System Extension
These skills allow agents to extend their own capability boundaries.
*   **`@[mcp-builder]`**: Build MCP (Model Context Protocol) servers to connect external tools and data.
*   **`@[skill-creator]`**: Create new skills or update existing ones.
*   **`@[writing-skills]`**: A subset of tools to assist in writing, editing, and verifying skill files.
*   **`@[dispatching-parallel-agents]`**: Dispatch parallel tasks to multiple agents for processing.

---

## 🌟 Credits & Sources

This project integrates core ideas or skill implementations from the following excellent open-source projects. Respect to the original authors:

- **[Anthropic Skills](https://github.com/anthropics/skills)**: Document collaboration, frontend design, theme creation, skill authoring, MCP development and web app testing.
- **[UI/UX Pro Max Skills](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)**: Top-tier UI/UX design intelligence, providing full design schemes for colors, layouts, etc.
- **[Superpowers](https://github.com/obra/superpowers)**: A toolkit and workflow inspiration aimed at giving LLMs "superpowers."
- **[Planning with Files](https://github.com/OthmanAdi/planning-with-files)**: Implements a Manus-style file-based task planning system to enhance persistent memory for complex tasks.
- **[NotebookLM](https://github.com/PleasePrompto/notebooklm-skill)**: Knowledge retrieval and Q&A skill implementation based on Google NotebookLM.
- **[Agent-Skills-for-Context-Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering)**: Compression, optimisation, file-backed context and memory systems.
- **[Obsidian Skills](https://github.com/kepano/obsidian-skills)**: Professional Obsidian integration skills, including JSON Canvas and enhanced Markdown support.
- **[Remotion Skills](https://github.com/remotion-dev/skills)**: Official Remotion skills for AI agents to create videos programmatically.
- **[Vercel Agent Skills](https://github.com/vercel-labs/agent-skills)**: Official Vercel skills for React best practices, composition patterns, and web design guidelines.
- **[Supabase Agent Skills](https://github.com/supabase/agent-skills)**: Official Supabase skills for Postgres performance optimization and best practices.
- **[Baoyu Skills](https://github.com/JimLiu/baoyu-skills)**: Translation, Markdown formatting, images, diagrams and content extraction.

