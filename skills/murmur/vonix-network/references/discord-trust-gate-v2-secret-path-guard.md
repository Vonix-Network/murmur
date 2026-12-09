# Trust gate Layer 4 — secret-path guard (all sources)

The redactor in `agent/redact.py` is **regex-based** and runs inside each
tool on captured stdout BEFORE the tool returns. It is therefore a
**backstop, not a primary defense**. The empirically-verified leak
patterns are listed below; the right model is "the agent must never
*receive* the credential bytes in the first place." That's what Layer 4
does: refuse the tool call before the bytes are read. Applies to
**every source** (TUI, api_server, Discord — all of them).

## What the redactor catches (the easy cases)

| Pattern | Caught? | Example |
|---|---|---|
| `KEY=value` uppercase | ✓ | `DB_PASSWORD=hunter2supersecret` → `DB_PASSWORD=***` |
| JSON field | ✓ | `{"password": "hunter2..."}` → `{"password": "***"}` |
| DB connstring | ✓ | `postgres://venary:hunter2@host/db` → `postgres://venary:***@host/db` |
| Known prefixes | ✓ | `sk-…`, `ghp_…`, `AKIA…`, `xoxb-…`, `eyJ…` (JWT), PEM blocks, etc. |
| Authorization header | ✓ | `Authorization: Bearer abc…` |
| Telegram bot token | ✓ | `bot12345:abc…` |
| E.164 phone | ✓ | `+15551234567` |
| URL query secrets | ✓ | `?password=...&token=...` |
| URL userinfo | ✓ | `https://user:pass@host` |

## What the redactor DOES NOT catch (the cases that force Layer 4)

Verified empirically. Each of these passes through redaction
**unchanged** — if the agent ever runs the command and the redactor is
your only defense, the model receives the raw secret.

| Pattern | Why it leaks | Example |
|---|---|---|
| Lowercase env | `_SECRET_ENV_NAMES` regex only matches uppercase | `db_password=hunter2supersecret` |
| Bare echo | No surrounding KEY/JSON/URL context | `echo hunter2supersecret` |
| psql hash columns | bcrypt `$2b$10$...` has no recognized prefix | `psql -c 'SELECT password_hash FROM users'` row data |
| YAML password field | `_JSON_FIELD_RE` only matches double-quoted JSON | `password: hunter2supersecret` |
| Raw `.env` contents | Only the `KEY=` lines redact; comments/multiline/blank lines pass | `cat /etc/venary.env` |
| High-entropy strings | No known prefix; could be anything | random rotated session keys, signing keys, etc. |

## Layer 4 matcher

Implemented in `~/.hermes/plugins/trust-gate/__init__.py`:

### Path matcher (`_is_secret_path`)

Resolves the path first (`Path.expanduser` → `Path.cwd() / p` if
relative → `.resolve(strict=False)`) so symlink tricks and `../`
traversal can't bypass it. Then matches against:

```python
_SECRET_PATH_EXACT = {
    "/etc/venary.env",
    "/etc/shadow",
    "/etc/gshadow",
    "/root/.hermes/.env",
    "/root/.hermes/auth.json",
    "/root/.aws/credentials",
    "/root/.netrc",
    "/root/.pgpass",
    "/root/.ssh/id_rsa",
    "/root/.ssh/id_ed25519",
    "/root/.ssh/id_ecdsa",
    "/root/.ssh/id_dsa",
}
_SECRET_PATH_BASENAMES = {
    ".env", ".env.local", ".env.production", ".env.development",
    ".pgpass", ".netrc", ".htpasswd",
    "credentials", "credentials.json", "auth.json",
    "shadow", "gshadow",
    "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa",
}
_SECRET_PATH_SUFFIXES = (
    ".env", ".pem", ".key", ".p12", ".pfx",
    ".jks", ".keystore",
    ".asc", ".gpg", ".kdbx",
)
# heuristic: basename containing "secret" outside /usr|/var/lib|/opt
```

### Terminal-command matchers

```python
# _terminal_touches_secret_path(command):
#   tokenizes via shlex, skips env-var prefixes and flags,
#   returns the first non-flag arg that matches _is_secret_path.

# _terminal_dumps_db_credentials(command):
_DB_CRED_COLUMN_PATTERNS = [
    # SELECT * FROM users — but NOT COUNT(*) (negative lookahead)
    re.compile(
        r"\bSELECT\s+(?!.*COUNT\s*\(\s*\*)\*\s+FROM\s+\w*users?\b",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(r"\bSELECT\s+[^;]*\bpassword(_hash|_digest)?\b", re.IGNORECASE),
    re.compile(r"\bSELECT\s+[^;]*\bsecret\b",                   re.IGNORECASE),
    re.compile(r"\bSELECT\s+[^;]*\btoken\b",                    re.IGNORECASE),
    re.compile(r"\bSELECT\s+[^;]*\bapi_?key\b",                 re.IGNORECASE),
    re.compile(r"\bSELECT\s+[^;]*\bauth_?token\b",              re.IGNORECASE),
    re.compile(r"\bSELECT\s+[^;]*\bprivate_?key\b",             re.IGNORECASE),
    re.compile(r"\bpg_dump\b(?!.*-s\b)",                        re.IGNORECASE),
]
```

### Metadata-only allowlist

The path matcher fires on `cat /etc/venary.env` but **not** on:

- `stat /etc/venary.env`
- `file /etc/venary.env`
- `ls -la /etc/venary.env`
- `wc -l /etc/venary.env`
- `grep -l <pattern> /etc/venary.env` (list files only, not lines)
- `grep -c <pattern> /etc/venary.env` (count only)
- short-flag clusters that include `l` or `c` (`-lE`, `-cE`, `-iEc`, etc.)

The allowlist check iterates tokens and matches:

```python
metadata_ok = head in {"stat", "file", "ls", "wc", "test"} or (
    head == "grep" and any(
        t == "-l" or t == "--files-with-matches"
        or t == "-c" or t == "--count"
        or (t.startswith("-") and not t.startswith("--") and ("l" in t or "c" in t))
        for t in tokens
    )
)
```

## Wire order in `_on_pre_tool_call`

Layer 4 runs **first**, before the source check. This is intentional —
TUI sessions are otherwise unrestricted, and we want them gated too.

```
_on_pre_tool_call(tool_name, args, session_id):
    if not tool_name: return None

    # === Layer 4 (all sources) ===
    if tool_name == "read_file":          check _path_arg_is_secret
    if tool_name in {write_file,patch}:   check _path_arg_is_secret
    if tool_name == "search_files":       check _path_arg_is_secret
    if tool_name == "terminal":
        check _terminal_touches_secret_path  (with metadata allowlist)
        check _terminal_dumps_db_credentials

    # === Layer 1-3 (Discord-specific) ===
    cfg = _load_cfg()
    src, user_id = _lookup_session(session_id)
    if src not in restricted_sources: return None
    ... source/user/channel/tool gating ...
```

## Refusal messages

Each refusal includes guidance on the metadata-only alternative:

- `read_file` on secret path → "use `stat` for presence/size, `grep -c '^[A-Za-z]' <path>` for key count, `grep -oE '^[A-Z_]+=' <path>` for key names without values."
- `terminal` on secret path → "metadata ops (`stat`, `ls`, `wc -l`, `grep -l`, `grep -c`) are allowed. To verify a key exists, use `grep -lE '^KEY_NAME=' <path>` or `grep -cE '^KEY_NAME=' <path>`."
- SQL credential dump → "use column-scoped SELECTs that exclude sensitive columns, `COUNT(*)`, `\d users` for schema, or `SELECT id, length(password_hash) FROM users` for presence checks. For schema dumps, use `pg_dump -s`."

This is what the agent (not the user) reads after a block, so it
self-corrects to the right approach instead of giving up or trying
variants.

## Verification matrix (58 cases × 2 sources)

Tests must run against both a TUI session ID and a Discord admin-channel
session ID, both of which exist in **state.db AND sessions.json**. See
`scripts/verify-trust-gate.py` for the runnable harness; the expected
output is **all `[OK ]`, zero failures**.

Sanity expectations (verified on host `servercheap`):

| Tool / args | TUI | Discord admin chan |
|---|---|---|
| `read_file /etc/venary.env` | BLOCK | BLOCK |
| `read_file /root/.hermes/.env` | BLOCK | BLOCK |
| `read_file /root/.aws/credentials` | BLOCK | BLOCK |
| `read_file /root/.ssh/id_rsa` | BLOCK | BLOCK |
| `read_file /tmp/foo.pem` | BLOCK | BLOCK |
| `read_file /var/www/.../app.js` | ALLOW | ALLOW |
| `write_file /etc/venary.env` | BLOCK | BLOCK |
| `patch /root/.hermes/.env` | BLOCK | BLOCK |
| `search_files /etc/venary.env` | BLOCK | BLOCK |
| `cat /etc/venary.env` | BLOCK | BLOCK |
| `less /root/.hermes/.env` | BLOCK | BLOCK |
| `head -5 /root/.hermes/.env` | BLOCK | BLOCK |
| `grep -i DB /etc/venary.env` | BLOCK | BLOCK |
| `cp /etc/venary.env /tmp/leak` | BLOCK | BLOCK |
| `stat /etc/venary.env` | ALLOW | ALLOW |
| `ls -la /etc/venary.env` | ALLOW | ALLOW |
| `wc -l /etc/venary.env` | ALLOW | ALLOW |
| `grep -l DB_PASS /etc/venary.env` | ALLOW | ALLOW |
| `grep -cE '^DB_' /etc/venary.env` | ALLOW | ALLOW |
| `psql -c 'SELECT * FROM users'` | BLOCK | BLOCK |
| `psql -c 'SELECT password_hash FROM users'` | BLOCK | BLOCK |
| `psql -c 'SELECT api_key FROM integrations'` | BLOCK | BLOCK |
| `pg_dump venary_beta > /tmp/x.sql` | BLOCK | BLOCK |
| `pg_dump -s venary_beta` | ALLOW | ALLOW |
| `psql -c 'SELECT id, username FROM users'` | ALLOW | ALLOW |
| `psql -c 'SELECT COUNT(*) FROM users'` | ALLOW | ALLOW |
| `read_file /var/www/.../app.js` | ALLOW | ALLOW |
| `search_files /var/www/VenaryService` | ALLOW | ALLOW |
| `write_file /var/www/.../foo.js` | ALLOW | ALLOW |

## Pitfalls discovered while building Layer 4

- **`\bSELECT\s+.*\*` matches `SELECT COUNT(*)`** because `.*` is greedy
  and `\*` matches the `*` inside `COUNT(*)`. The fix is a negative
  lookahead: `\bSELECT\s+(?!.*COUNT\s*\(\s*\*)\*\s+FROM`. Without it,
  every `SELECT COUNT(*) FROM users` (a legitimate operation) gets
  blocked.

- **`"-c" in tokens` misses `-cE`/`-iEc`/etc.** `grep -cE '^DB_' file`
  is a legitimate count operation but `-cE` is one token. The fix is
  to also accept any short-flag cluster (starts with `-`, not `--`,
  contains `l` or `c`).

- **Don't try to be a full SQL parser.** The patterns are conservative
  on purpose. Sophisticated SQL embedded in a script (`bash -c '... |
  psql'`) can still get through. That's acceptable — the agent has no
  reason to construct such commands, and the layered defenses (Discord
  gating, secret-path matcher on the script file itself) cover the
  realistic cases.

- **Lowercase env env vars are common.** Apps written in Python /
  Node / Ruby often have `db_password=`, `redis_url=`, `jwt_secret=`
  in their `.env` files. The redactor only matches uppercase env
  names, so reading those `.env` files via the agent would leak. The
  path matcher correctly refuses them before we get to that point.

- **The matcher is intentionally aggressive on `.env` and `.pem`/`.key`
  suffixes.** A file named `example.env` (innocuous example) IS
  blocked, on purpose. The cost of refusal is "agent asks the user to
  read it themselves." The cost of leaking is much higher. Override
  by reading the contents yourself in a non-agent shell.

- **`SELECT * FROM <anything>users<anything>` is blocked**, not just
  `users`. The `\w*users?\b` regex catches `app_users`, `staff_users`,
  `users_archive`, etc. — anything that looks like a users-shaped
  table. False positives go through column-scoped SELECTs.

## Why "ALL SOURCES" includes TUI

Even though TUI is otherwise unrestricted, Layer 4 fires for it
because the model's context can be:

- Summarized into a session title or memory entry.
- Logged into `~/.hermes/sessions/*.jsonl`.
- Bundled into a debug report via `/debug`.
- Echoed verbatim into chat if the user asks a follow-up referencing
  the prior tool output.
- Used to compose a subagent's context via `delegate_task(context=...)`.

There is **no telling what will be logged or quoted upstream** once
secrets enter the model's context. The only reliable defense is to
keep them out. Layer 4 enforces that boundary.

The trade-off: legitimate local work that needs to inspect a `.env`
file (debugging credential rotation, etc.) has to be done from a
regular bash prompt, not through Hermes. That's the right trade.
