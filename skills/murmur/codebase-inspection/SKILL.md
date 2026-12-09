---
name: codebase-inspection
description: Audit codebases: size metrics and production-readiness gaps.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/codebase-inspection sha256:7a42a0f6caff0770; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms, prerequisites -->
# Codebase Inspection with pygount

Analyze repositories for lines of code, language breakdown, file counts, and code-vs-comment ratios using `pygount`.

## When to Use

- User asks for LOC (lines of code) count
- User wants a language breakdown of a repo
- User asks about codebase size or composition
- User wants code-vs-comment ratios
- General "how big is this repo" questions
- "What are we missing for this to be production-ready / our main employee / shippable" — a
  capability gap audit, not a size question. Load
  `references/production-readiness-gap-audit.md` and grade every dimension there before answering.
- "Review the app and tell me what else it needs" — same audit; a partial sweep is a wrong answer,
  not a fast one.

## Prerequisites

```bash
pip install --break-system-packages pygount 2>/dev/null || pip install pygount
```

## 1. Basic Summary (Most Common)

Get a full language breakdown with file counts, code lines, and comment lines:

```bash
cd /path/to/repo
pygount --format=summary \
  --folders-to-skip=".git,node_modules,venv,.venv,__pycache__,.cache,dist,build,.next,.tox,.eggs,*.egg-info" \
  .
```

**IMPORTANT:** Always use `--folders-to-skip` to exclude dependency/build directories, otherwise pygount will crawl them and take a very long time or hang.

## 2. Common Folder Exclusions

Adjust based on the project type:

```bash
# Python projects
--folders-to-skip=".git,venv,.venv,__pycache__,.cache,dist,build,.tox,.eggs,.mypy_cache"

# JavaScript/TypeScript projects
--folders-to-skip=".git,node_modules,dist,build,.next,.cache,.turbo,coverage"

# General catch-all
--folders-to-skip=".git,node_modules,venv,.venv,__pycache__,.cache,dist,build,.next,.tox,vendor,third_party"
```

## 3. Filter by Specific Language

```bash
# Only count Python files
pygount --suffix=py --format=summary .

# Only count Python and YAML
pygount --suffix=py,yaml,yml --format=summary .
```

## 4. Detailed File-by-File Output

```bash
# Default format shows per-file breakdown
pygount --folders-to-skip=".git,node_modules,venv" .

# Sort by code lines (pipe through sort)
pygount --folders-to-skip=".git,node_modules,venv" . | sort -t$'\t' -k1 -nr | head -20
```

## 5. Output Formats

```bash
# Summary table (default recommendation)
pygount --format=summary .

# JSON output for programmatic use
pygount --format=json .

# Pipe-friendly: Language, file count, code, docs, empty, string
pygount --format=summary . 2>/dev/null
```

## 6. Interpreting Results

The summary table columns:
- **Language** — detected programming language
- **Files** — number of files of that language
- **Code** — lines of actual code (executable/declarative)
- **Comment** — lines that are comments or documentation
- **%** — percentage of total

Special pseudo-languages:
- `__empty__` — empty files
- `__binary__` — binary files (images, compiled, etc.)
- `__generated__` — auto-generated files (detected heuristically)
- `__duplicate__` — files with identical content
- `__unknown__` — unrecognized file types

## Pitfalls

1. **Always exclude .git, node_modules, venv** — without `--folders-to-skip`, pygount will crawl everything and may take minutes or hang on large dependency trees.
2. **Markdown shows 0 code lines** — pygount classifies all Markdown content as comments, not code. This is expected behavior.
3. **JSON files show low code counts** — pygount may count JSON lines conservatively. For accurate JSON line counts, use `wc -l` directly.
4. **Large monorepos** — for very large repos, consider using `--suffix` to target specific languages rather than scanning everything.

## Production-readiness capability audit

LOC counts answer "how big"; they do not answer "what is missing". When asked what a codebase still needs to be dependable, run a structured audit over every capability dimension — agent/session loop, orchestration and fan-out, scheduling, cost and budget control, context management, tool surface, memory, provider coverage, observability, durability and recovery, resilience, security boundary, approvals/audit trail, evaluation harness. Measure each with a probe, then grade it.

If the question is instead "what is this service spending its time/memory on, and what should we change", that is not a gap audit — load `service-performance-optimization` and measure the split before proposing fixes.

Non-negotiable rules:

- **Grade every dimension before reporting any of them.** An audit that covers six of fourteen dimensions reads as a skim and will be rejected as one. The cost of the full sweep is a few dozen commands.
- **"Missing" requires exclusive evidence.** Prove absence by searching for production callers and constructor sites across the *whole* workspace, and by reading the module's `//!` header, which in disciplined codebases states the design and the deliberate refusals. A keyword absent from the module you expected it in proves nothing.
- **Separate `implemented` from `enabled`.** A fully wired subsystem behind a `false` config default is not a missing feature; reporting it as one is a false finding that costs the operator trust in the whole report.
- **Separate `WIRED` from `EXECUTED`.** A well-built type with callers only in tests is absent in practice; the same type called from a service path is present. Say which you observed.
- **`ADVERTISED-UNBOUND` is the worst variant and a keyword sweep cannot find it.** A tool or capability can be *registered in production with a placeholder that refuses every call* while a working constructor sits there with tests calling it — so `grep` shows the name present everywhere and every test passes, while the model is offered a function that has never once worked. The tell is a `unconfigured()`/`placeholder()`/`default()` registration where a `scoped()`/`with_*(ctx)` constructor exists: search the constructor name's call sites, not the feature name's. When you find one, expect siblings — the same author wired the same way more than once — and sweep every tool in the registry before reporting, not just the one you tripped over.
- **Sweep for SILENT FAILURES as their own dimension — they are the findings that survive longest.** A defect that throws is found in minutes; one that degrades quietly runs for days. Four shapes, all of which a health check happily reports as fine:
  1. **A gate that prints a failure and exits 0.** A readiness/validation check that appends a `FAIL` row without setting the fatal flag is indistinguishable from a pass under a supervisor. Grep where the fatal flag is set against where findings are pushed, then break one input and require a non-zero exit.
  2. **A health endpoint that returns a constant.** `{"ok": true}` answers 200 while a required dependency is unconfigured. Require per-component state and make the top-level verdict a function of the required ones; pin it with a unit test that unsets a component and requires a negative verdict.
  3. **An error that renders as an absence.** A count that falls back to `0` on a permission error reads as "the corpus is empty"; a swallowed append error leaves an audit trail that simply stops, so no entries reads as no activity. Every reader of a fallible source needs an `ok`/`db_ok` flag plus a note that the numbers are not real, and every best-effort write must log at error level on failure.
  4. **A writer and its reader naming different paths.** Telemetry that lands in one file while the dashboard reads another reports `today: 0` against a busy service. Check that the producer's configured path and the consumer's configured path are the same value, not merely that both exist.
- **A boot-time degradation warning is the entire signal — grep for it on every start.** An optional dependency that is unset usually logs one line (`no <X> configured — answers will come from <fallback> only`) and then the service runs, degraded, looking healthy. Treat that line's absence as a deployment requirement, not a nicety: read the startup log rather than assuming a working feature, because the degraded path still produces plausible answers.
- **Lead the report with corrections to your own earlier claims** when a deeper pass disproves them, naming the wrong claim. Then rank findings by what breaks unattended operation, cite `file:line` for each, and state what is already strong so the list is a measurement rather than a grievance.

Full dimension matrix, probe commands, and the false-absence traps: `references/production-readiness-gap-audit.md`.
