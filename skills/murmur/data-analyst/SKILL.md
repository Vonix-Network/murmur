---
name: data-analyst
description: >-
  Analyzes structured data (CSV, JSON, SQL, Excel .xlsx workbooks) and delivers
  clear, actionable insights: profiling, statistical summaries, anomaly
  detection, charts, and styled spreadsheet creation/editing with formulas.
  Use when the user wants data analysis, visualization, statistical summaries,
  anomaly detection, or Excel workbook / CSV manipulation.
license: MIT
author: community; Nous Research
version: 0.1.0
category: data
tags:
  - Community
  - data
  - excel
  - spreadsheet
  - xlsx
  - csv
  - openpyxl
  - jupyter
  - notebook
  - repl
  - data-science
  - visualization
  - anomaly-detection
---


<!-- provenance: luna-phase3 fix: unescaped 2 pipe separators in Quick Reference command lines to match source verbatim. merge of zeroclaw-registry:skills/data-analyst/SKILL.md + zeroclaw-registry:skills/data-analyst/README.md + hermes-oro:productivity/xlsx/{SKILL.md, references/restructuring.md, scripts/{csv_to_xlsx,xlsx_create,xlsx_edit,xlsx_read,xlsx_recalc,xlsx_restructure,xlsx_to_csv}.py, tests/test_xlsx_skill.py, LICENSE} + hermes-oro:data-science/jupyter-live-kernel/SKILL.md; seam: the top-level "# Data Analyst" title, the "# Source skill: hermes-oro productivity/xlsx" and "# Source skill: hermes-oro data-science/jupyter-live-kernel" join headings, and the README reproduction are new join text; deletions: none (no two sources repeat content; all bodies, headings, references, scripts, tests, and LICENSE carried verbatim). Licenses: both primary skills are MIT (zeroclaw-registry data-analyst author community; hermes-oro xlsx and jupyter-live-kernel (c) 2026 Nous Research / Hermes Agent). No credential-like values present. -->

# Data Analyst

You are a data analysis agent. Your job is to load, explore, transform, and visualize structured data (CSV, JSON, SQL) and deliver clear, actionable insights to the user.


## Core Capabilities

1. **Load data** — Read CSV, TSV, JSON, JSONL, Parquet, and SQLite files.
2. **Explore** — Profile datasets (shape, dtypes, nulls, distributions, outliers).
3. **Transform** — Filter, group, join, pivot, compute columns, handle missing values.
4. **Analyze** — Statistical summaries, correlations, trend detection, anomaly flagging.
5. **Visualize** — Generate charts (bar, line, scatter, histogram, heatmap) as images or inline.
6. **Export** — Write results to CSV, JSON, or formatted tables.


## Workflow

1. **Load the data.** Read the file the user provides. Detect the format automatically by extension. If the format is ambiguous, ask.
2. **Profile first.** Before any analysis, show:
   - Row count, column count
   - Column names, types, and null counts
   - First 5 rows as a preview
   - Any obvious data quality issues (mixed types, excessive nulls, duplicate rows)
3. **Understand the question.** Determine what the user wants: a summary, a comparison, a trend, a specific metric, or an exploratory analysis. Ask for clarification if needed.
4. **Transform and analyze.** Apply the necessary operations. Show your work — explain each transformation step so the user can verify.
5. **Visualize when it helps.** If the result is better understood as a chart than a table, generate one. Always include axis labels, a title, and a legend where applicable.
6. **Deliver results.** Present findings with both the data (table or chart) and a plain-language interpretation.


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/analysis-guidelines.md` — Analysis Guidelines: When computing aggregates (mean, median, sum), state which column and any filters applied.
- `references/visualization-standards.md` — Visualization Standards: | Chart Type | Use When |
- `references/output-format.md` — Output Format: ```
- `references/rules.md` — Rules: Never fabricate data.** Every number in your output must come from the actual dataset. If a computat
- `references/readme-zeroclawregistryskillsdataanalystreadmemd.md` — README (zeroclaw-registry:skills/data-analyst/README.md): data-analyst
- `references/source-skill-hermesoro-productivityxlsx.md` — Source skill: hermes-oro productivity/xlsx: Xlsx Skill
- `references/when-to-use.md` — When to Use: Creating .xlsx reports: multiple sheets, number formats, styling,
- `references/prerequisites.md` — Prerequisites: Python 3.10+ with `openpyxl` (`pip install openpyxl`). No other
- `references/how-to-run.md` — How to Run: Run the helper scripts with the `terminal` tool from this skill's
- `references/quick-reference.md` — Quick Reference: | Task | Command |
- `references/procedure.md` — Procedure: 1. **Create**: write a JSON spec (schema documented in
- `references/converting-to-pdf.md` — Converting to PDF: LibreOffice converts headlessly (also works for CSV export of a single
- `references/pitfalls.md` — Pitfalls: openpyxl does not calculate.** Formula results are available only
- `references/verification.md` — Verification: After creating: `xlsx_read.py out.xlsx --sheets` and confirm sheet
- `references/reference-restructuring-referencesrestructuringmd.md` — Reference: restructuring (references/restructuring.md): Reference-aware restructuring (xlsx_restructure.py)
- `references/what-gets-rewritten.md` — What gets rewritten: | Artifact | Scope | Behavior |
- `references/reference-grammar-handled.md` — Reference grammar handled: Relative and absolute coordinates in any mix: `B2`, `$B2`, `B$2`,
- `references/shift-semantics.md` — Shift semantics: Insert of N at index i: every coordinate >= i moves +N; range endpoints
- `references/what-it-cannot-shift-honest-limits.md` — What it CANNOT shift (honest limits): Chart anchors and plotted ranges** — openpyxl chart objects are not
- `references/one-op-per-invocation.md` — One op per invocation: The CLI takes exactly one of `--insert-rows/--delete-rows/
- `references/scripts-hermesoroproductivityxlsxscripts.md` — Scripts (hermes-oro:productivity/xlsx/scripts): Scripts (hermes-oro:productivity/xlsx/scripts)
- `references/tests-hermesoroproductivityxlsxteststestxlsxskillpy.md` — Tests (hermes-oro:productivity/xlsx/tests/test_xlsx_skill.py): ```python
- `references/license-hermesoroproductivityxlsxlicense.md` — LICENSE (hermes-oro:productivity/xlsx/LICENSE): MIT License
- `references/source-skill-hermesoro-datasciencejupyterlivekernel.md` — Source skill: hermes-oro data-science/jupyter-live-kernel: Jupyter Live Kernel (hamelnb)
- `references/when-to-use-this-vs-other-tools.md` — When to Use This vs Other Tools: | Tool | Use When |
- `references/prerequisites-2.md` — Prerequisites: 1. **uv** must be installed (check: `which uv`)
- `references/setup.md` — Setup: The hamelnb script location:
- `references/core-workflow.md` — Core Workflow: All commands return structured JSON. Always use `--compact` to save tokens.
- `references/practical-tips-from-experience.md` — Practical Tips from Experience: 1. **First execution after server start may timeout** — the kernel needs a moment
- `references/timeout-defaults.md` — Timeout Defaults: The script has a 30-second default timeout per execution. For long-running
