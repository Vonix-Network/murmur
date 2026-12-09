---
name: sql-executor
description: >-
  Writes and executes PostgreSQL or Supabase SQL from natural-language requests and operates a
  running Postgres instance safely: schema inspection, read queries under a database-enforced
  read-only guarantee, and guarded migrations.
version: 0.1.0
author: 1mpossible-code
license: MIT
category: data
tags:
  - Community
  - postgres
  - psql
  - database
  - migration
  - devops
permissions:
  - shell_exec
---
<!-- provenance: luna-phase3 fix: closed the dangling final code fence inherited from commands.md; description rewritten third-person. merge of zeroclaw-registry:skills/sql-executor (README.md + SKILL.md + references/commands.md) + hermes-oro:devops/postgres-db-operations (SKILL.md + references/duplicate-index-retirement.md); seam: frontmatter (union description; author, license, and permissions from sql-executor; merged tags), the union title with its "## Overview" and "## Combining the two sources" join text, the seam lines that open the carried sections below, and the single bullet appended to the sql-executor "Rules" list scoping the no-confirmation ban to the natural-language request path; deletions: the source titles (README "# sql-executor", "# SQL Executor", "# Postgres DB Operations (Vonix VPS)", "# Duplicate PostgreSQL index retirement", "# sql-executor command reference") which are replaced by the carrying section headings, the duplicate "## Goals" list from sql-executor SKILL.md whose items repeat the README "What it does" bullets, and the heredoc, environment-variable, mutation-policy, size-limit, Supabase, and read-only-transaction passages duplicated between sql-executor SKILL.md and references/commands.md (kept once, in the commands.md section, which keeps its unique execution-model, confirmed-mutation, target-selection, and schema-discovery text); the sql-executor SKILL.md bullets pointing at references/commands.md are rewritten to point at the carrying section; no behavioural contradictions between sources, so no "Source conflict" section; secrets: none present in any source -->

# SQL Executor

Union of the ZeroClaw `sql-executor` skill (natural-language to SQL, safe execution, confirmation flow)
and the Hermes `postgres-db-operations` skill (operating a shared Postgres instance: retiring databases,
diagnosing latency, migrations, ownership, credential rotation, index retirement).
Use the first part to turn a request into SQL and run it safely; use the second part when the request is
about the instance itself — its databases, its performance, its migrations, or its indexes.


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/overview.md` — Overview: Write and run SQL for PostgreSQL databases, including Supabase projects that expose a Postgres conne
- `references/combining-the-two-sources.md` — Combining the two sources: Read-only exploration, schema discovery, and one-off reads: follow "SQL Executor (ZeroClaw registry)
- `references/sql-executor-zeroclaw-registry.md` — SQL Executor (ZeroClaw registry): The ZeroClaw registry skill — README followed by SKILL.md — is carried here verbatim; the README is 
- `references/command-reference.md` — Command reference: The sql-executor `references/commands.md` is carried here; read it before execution.
- `references/postgres-db-operations-vonix-vps.md` — Postgres DB Operations (Vonix VPS): The Hermes `postgres-db-operations` skill (SKILL.md followed by its `references/duplicate-index-reti
