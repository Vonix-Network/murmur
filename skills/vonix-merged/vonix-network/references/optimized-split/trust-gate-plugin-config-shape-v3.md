# trust-gate plugin config shape (v3)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Config (`~/.hermes/config.yaml` → `trust_gate:`) — minimal v3 shape:
- `restricted_sources: [discord]`
- `admin_channels: []` — intentionally empty (channel gating disabled)
- `restricted_tools: []`, `path_guarded_tools: []`, `admin_channel_required_tools: []` — all empty (allowlisted users have full tool access)
- `process_guarded: false`, `terminal_guard: false` — disabled
- `block_sudo: true` (still active — only `allowed_sudo_prefixes` may use sudo)
- `enforce_discord_user_allowlist: true` (defense-in-depth re-check of `DISCORD_ALLOWED_USERS` at the tool layer)
- `decline_unknown_users: true`, `unknown_user_reply: "..."` — the canned reply text

### ⚠️ `hermes config set` list-typing pitfall

`hermes config set trust_gate.admin_channels '[]'` writes the literal **string** `'[]'`, not an empty YAML list. The plugin's `_load_cfg()` does `isinstance(val, list)` and silently falls back to `_DEFAULTS[key]` on a string — so a stringified `'[]'` reactivates the OLD channel-gating defaults without any visible error. Always verify what was stored:

```sh
python3 -c "
import yaml
tg=yaml.safe_load(open('/root/.hermes/config.yaml'))['trust_gate']
for k in ['admin_channels','restricted_tools','path_guarded_tools','admin_channel_required_tools']:
    v=tg.get(k); print(f'{k}: type={type(v).__name__} val={v!r}')
"
```

If you see `type=str val='[]'` instead of `type=list val=[]`, fix with a direct yaml rewrite (not `hermes config set`):

```sh
python3 - <<'PY'
import yaml, pathlib
p = pathlib.Path("/root/.hermes/config.yaml")
c = yaml.safe_load(p.read_text())
tg = c.setdefault("trust_gate", {})
for k in ("admin_channels","restricted_tools","path_guarded_tools","admin_channel_required_tools"):
    if tg.get(k) == "[]":
        tg[k] = []
p.write_text(yaml.safe_dump(c, sort_keys=False, default_flow_style=False))
PY
```

### Temporarily revoking a user for testing

Safe workflow (no secret values in transcript):
1. `cp -a ~/.hermes/.env ~/.hermes/.env.bak.$(date +%s)`
2. Run a python heredoc that reads `~/.hermes/.env`, filters the target ID out of `DISCORD_ALLOWED_USERS`, and writes the file in-place with `chmod 600`. Never `cat` or `grep` the value side of the env line.
3. `hermes gateway stop && hermes gateway run` in `background=true` with watch_patterns. Plain `hermes gateway restart` errors with "linger is not enabled" on headless root-owned setups; use stop+run instead.
4. Restore with `cp ~/.hermes/.env.bak.<ts> ~/.hermes/.env && hermes gateway stop && hermes gateway run`.

**Universal secret-path guard (ALL SOURCES including TUI).** Independent of source/user/channel. Refuses any tool call whose path or command targets a known credential file, or whose SQL would dump credential-bearing columns. The model never sees those bytes — this is the **primary** secret defense, not the regex redactor. Applies to `read_file`/`write_file`/`patch`/`search_files` against any of: exact paths (`/etc/venary.env`, `/etc/shadow`, `~/.hermes/.env`, `~/.hermes/auth.json`, `~/.aws/credentials`, `~/.pgpass`, `~/.netrc`, `~/.ssh/id_*`), basenames (`.env*`, `.pgpass`, `.netrc`, `.htpasswd`, `credentials*`, `auth.json`, `shadow*`, `id_rsa`, `id_ed25519`, `id_ecdsa`, `id_dsa`), suffixes (`*.env`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.jks`, `*.keystore`, `*.asc`, `*.gpg`, `*.kdbx`), and any basename containing `"secret"` outside `/usr|/var/lib|/opt`. Also blocks `terminal` referencing those paths as non-flag args, and SQL matching `SELECT *` from a users-like table (negative-lookahead excludes `COUNT(*)`), `SELECT password_hash/secret/token/api_key/auth_token/private_key`, and `pg_dump` without `-s`. Allowed metadata-only on secret paths: `stat`, `file`, `ls`, `wc`, `grep -l`, `grep -c` (presence/count, no line content); `pg_dump -s`, `SELECT COUNT(*)`, and column-scoped queries that don't name a credential column.

PII redaction (`privacy.redact_pii: true`) and the regex secret redactor (`security.redact_secrets: true`) are both ON — but **the redactor is a BACKSTOP, not a primary defense**. Empirically verified leak patterns the regex does NOT catch: lowercase env (`db_password=...`), bare echoed values (`echo $DB_PASS` → just the value with no context), YAML `password: foo`, psql output containing bcrypt hash columns, arbitrary high-entropy strings without a known prefix. The redactor catches uppercase `KEY=value`, known-prefix tokens (`sk-…`, `ghp_…`, `AKIA…`, JWTs `eyJ…`), DB connstring passwords, JSON `"password": "..."` fields, and PEM blocks. Treat the secret-path guard as the actual defense and the redactor as defense-in-depth on top of it.

**Editing the plugin requires a TUI session.** Discord allowlisted users can also edit it (Tier 2 has full access in v3), but TUI is the safer path because a broken plugin could lock you out of Discord. Restart the gateway after code edits: `hermes gateway stop && hermes gateway run` (background). Config-only changes are live within 30 s without restart.

The plugin reads `DISCORD_ALLOWED_USERS` directly from `~/.hermes/.env` (cached 30 s). Session source + user_id come from `state.db.sessions` (with `parent_session_id` walk for delegated children) with a `sessions/sessions.json` fallback for brand-new sessions whose DB row hasn't finalized. chat_id + parent_chat_id come from `sessions/sessions.json`.

The user-facing summary document is at `/root/HowDiscordAIWorks.md` and includes 6 sanity-check scripts (gateway up, plugin loaded, gate enforcing for both sources, real-world Discord test, secret-path guard verification). Regenerate it whenever the model changes.

See `references/discord-trust-gate-v2-secret-path-guard.md` for the Layer 4 design — the redactor leak analysis (which patterns slip through), the full secret-path matcher (exact/basename/suffix/heuristic), the SQL credential-dump regexes (and why `\\bSELECT\\s+.*\\*` is wrong — it matches `COUNT(*)`), the metadata-only allowlist semantics, and the 58-case verification matrix (29 cases × {TUI, Discord admin chan} all passing).

See `references/discord-trust-gate.md` for the full tier-by-tier matrix, both hook flows, the parent-chain + sessions.json fallback, the chat_id/parent_chat_id resolution, the verification script, and pitfalls (Discord thread-ID-vs-user-ID confusion, native auto-threading, plugin module cache during testing, `Path.cwd()` traps).
