<!-- part of the murmur merged skill 'sql-executor' (cluster OC11); extracted verbatim from the merged body for on-demand loading -->

## SQL Executor (ZeroClaw registry)

The ZeroClaw registry skill — README followed by SKILL.md — is carried here verbatim; the README is the installation and summary surface.

### Install

```bash
zeroclaw skills install sql-executor
```

### What it does

- translates user requests into SQL
- inspects schema before guessing table or column names
- executes unconfirmed read queries inside a database-enforced read-only transaction
- asks for confirmation before writes or schema changes
- works with PostgreSQL and Supabase Postgres connection strings
- avoids asking users to paste database credentials into chat

### Permissions

- `shell_exec` — required to run `psql` and optional `supabase` CLI commands

### Requirements

- `psql` available in your `PATH`
- optional: Supabase CLI if you want `supabase status` for local projects
- a database connection string stored outside the conversation in one of these env vars:
  - `DATABASE_URL`
  - `POSTGRES_URL`
  - `POSTGRES_URL_NON_POOLING`
  - `SUPABASE_DB_URL`
  - `SUPABASE_DATABASE_URL`

Do not paste database URLs or passwords into chat. Set the env var locally or use the host's local secret/config mechanism.

### Example prompts

- `List all public tables in my database`
- `Show the 20 newest users created this week`
- `Count orders by status for the last 30 days`
- `Add a nullable last_seen_at column to profiles`
- `Delete test users with email ending in example.com`

### Safety model

Read-only queries can be executed without confirmation only inside a database-enforced read-only transaction/session. If a query attempts a write or side effect and fails under that guard, it must be rerouted through the explicit mutation-confirmation flow.

For mutating queries like `insert`, `update`, `delete`, `alter`, `drop`, and `truncate`, the skill should:

1. draft the SQL
2. explain the impact
3. ask for confirmation
4. execute only after approval
5. verify the result with a follow-up query when useful

For execution, the skill passes generated SQL to `psql` through stdin/heredoc instead of embedding the SQL inside shell-quoted inline command arguments. Unconfirmed reads are wrapped in `BEGIN READ ONLY; ... COMMIT;`.

### Notes for Supabase

Supabase uses PostgreSQL, so the skill executes SQL through `psql` using the project's Postgres connection string after the user stores it outside the conversation.
For local Supabase projects, run `supabase status` in your own terminal and set one of the supported env vars from that output.

### Workflow

1. **Understand the request.** Decide whether the user wants schema discovery, a read query, a data fix, or a schema change.
2. **Inspect first when needed.** If table or column names are not certain, query `information_schema` before writing the final SQL.
3. **Draft the SQL.** Keep it minimal and explicit. Avoid `select *` unless the user asks for it.
4. **Classify risk.**
   - Read path: `select`, metadata queries, and non-ANALYZE `explain` statements that can run under a database-enforced read-only guard
   - Mutation path: `insert`, `update`, `delete`, `alter`, `drop`, `truncate`, `create`, `grant`, `revoke`, side-effecting functions, data-modifying CTEs, and `explain analyze`
5. **Execute safely.**
   - Unconfirmed reads may run only inside a database-enforced read-only transaction/session.
   - Any query that fails under the read-only guard because it attempted a write or side effect must be rerouted through the mutation-confirmation flow. Do not retry it outside the guard without confirmation.
   - Mutating queries must be shown to the user first with a short impact summary, then executed only after confirmation.
6. **Verify the outcome.** After a mutation, run a small follow-up query when practical.
7. **Report clearly.** Share the SQL and a concise summary of the result. Do not reveal credential values.

### Execution Rules

#### 1) Connection handling
- Use only a database URL that is already available through an environment variable or host-provided local secret/config mechanism.
- Never ask the user to paste a full database URL, database password, or other credential into the conversation.
- Never print full secrets back to the user.
- If multiple database URL variables are present, ask the user to choose by variable name only.
- If the user accidentally shares a credential in chat, do not use it. Tell them to rotate it and set the replacement outside the conversation.

#### 2) Command style
Use strict `psql` execution with error stopping and paging disabled. Pass generated SQL through stdin with a single-quoted heredoc delimiter. For unconfirmed reads, always combine this with the read-only transaction pattern below.

Do not interpolate generated SQL into an inline shell command. SQL often contains quotes, semicolons, dollar-quoted strings, or user-provided literal values, and shell quoting mistakes can change what reaches Postgres.

When using a heredoc:
- choose a delimiter that does not appear in the SQL body
- keep the delimiter single-quoted so the shell does not expand SQL text
- keep credentials in environment variables, not in the command text

#### 3) Unconfirmed read execution
Unconfirmed reads must fail closed at the database boundary. Run every unconfirmed read, metadata inspection, and schema discovery query inside a read-only transaction/session:

```bash
psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -P pager=off <<'__ZEROCLAW_SQL__'
BEGIN READ ONLY;
SET LOCAL statement_timeout = '30s';

select now();

COMMIT;
__ZEROCLAW_SQL__
```

Rules for unconfirmed reads:
- Put the generated read SQL between `SET LOCAL` and `COMMIT`.
- Do not include generated transaction-control statements such as `begin`, `commit`, `rollback`, `savepoint`, or `set transaction` in the user SQL body.
- If the read-only guard rejects the statement, stop and route the request through mutation confirmation.
- Treat data-modifying CTEs and side-effecting functions as mutation-path requests, even if the SQL starts with `select`.
- `EXPLAIN ANALYZE` executes the target statement and is not automatically read-only. Run it only under the read-only guard when appropriate, or require explicit mutation confirmation.

#### 4) Read query defaults
- Add `limit 100` for exploratory result sets unless the user asks otherwise.
- Prefer explicit column lists.
- Add `order by` when recency or ranking matters.
- Use aggregates for counts and summaries instead of dumping huge tables.

#### 5) Mutation safety
Before any mutating SQL:
- show the exact SQL
- explain which rows or objects are affected
- mention whether the action is reversible
- ask for confirmation

After confirmation:
- execute the SQL through stdin/heredoc, not inline shell quoting
- use an explicit transaction for multi-step changes when practical
- capture the affected row count or command result
- run a verification query when useful, using the read-only guard for verification reads

#### 6) Supabase specifics
- Treat Supabase as PostgreSQL for SQL execution.
- If the user says “Supabase” but no connection variable is configured, ask them to set one of the supported environment variables from their Supabase project's Postgres connection settings. Do not ask them to paste the connection string in chat.
- For local Supabase, the common default target can be placed in an environment variable such as `SUPABASE_DB_URL`.

### Output format

Use this structure:

```text
Target: [environment variable name or local target label]
Mode: [read-only or mutating]
SQL:
[query]

Result:
[short summary]
```

For mutating queries awaiting approval, use:

```text
Target: [environment variable name or local target label]
Mode: mutating
Impact: [what will change]
SQL:
[query]

Awaiting confirmation.
```

### Rules

- Never invent table or column names when schema inspection is possible.
- Never run mutating SQL without confirmation.
- Never ask users to paste credentials into chat.
- Never expose full credentials in the response.
- Never embed generated SQL inside a shell-quoted inline `psql` command.
- Never run an unconfirmed read outside a database-enforced read-only transaction/session.
- If a query fails, show the relevant error and propose a corrected query.
- Prefer transactional thinking for risky multi-step changes.
- When the request is ambiguous, ask one focused question instead of guessing.
- The ban on mutating SQL without confirmation covers the natural-language request path; on the Vonix VPS the procedures in "Postgres DB Operations (Vonix VPS)" govern `VACUUM`, `pg_terminate_backend`, `DROP DATABASE`, and role changes by their own read-back gates, and still require the user's authorization for the operation as a whole.
