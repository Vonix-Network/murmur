<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

1. Snowflake columns in this schema are `TEXT`: `WHERE channel_id = '1571…'`. A bare
   integer gives `operator does not exist: text = bigint`, which reads like a schema
   problem and burns turns; `\d <table>` (or
   `information_schema.columns`) settles the column type in one call.
2. Quoting through `ssh ... '...'` collapses nested quotes. Pipe a heredoc instead:
   `ssh host 'bash -s' <<'REMOTE' … REMOTE`, and define a `Q()` helper that runs
   `sudo -u postgres psql -d "$DB" -At -c "$1"`.
3. `-At` (unaligned, tuples-only) keeps DB output compact; `-c "\d table"` output is
   pipe-delimited and fine to read directly.
4. The DB name is not stable across hosts — enumerate `pg_database` first instead of
   carrying a remembered name forward.
5. A `MEMBER_MOVE` entry whose `options.member_id` is a real member is the tempvoice
   bot moving a room owner in; the same `action_type` with a bot `user_id` and no
   `member_id` is a bulk/mod action. Read `options` before concluding who moved whom.
6. Voice XP only accrues for stays `>= 60` seconds; a sub-minute in-and-out leaves a
   timestamp update with **no** `voice_seconds` change. Absence of `voice_seconds`
   growth therefore means "no qualifying stay", not "never connected".

# check-bot-schema.py

```python
#!/usr/bin/env python3
"""Verify that every column named in the bot's SQL actually exists on its table.

A wrong column NAME fails at runtime, not at compile time, and the caller usually
renders it as a misleading domain error -- a missing `color` column surfaced to
the user as `panel_not_found`, because the panel SELECT failed and the handler
read the driver error as "no such row".

This is the companion to check-bot-types.py:
  check-bot-types.py   -> is the column's TYPE what the Rust read expects?
  check-bot-schema.py  -> does the column NAME exist at all?

Run on a host that can reach the bot database as a superuser (the queries use
information_schema only -- it never reads row data).

    python3 check-bot-schema.py [path/to/crates/bot/src] [dbname]

Exits non-zero and names each missing column, so it can gate a deploy.
"""

import re
import subprocess
import sys
import pathlib

DEFAULT_SRC = "crates/bot/src"
DEFAULT_DB = "vonix_bot"

# SQL statement starts worth scanning. Kept narrow so a prose string that merely
# contains the word "select" is not mistaken for a query.
STATEMENT = re.compile(
    r'"\s*(SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b', re.I
)

SQL_KEYWORDS = {
    "select", "from", "where", "and", "or", "not", "null", "is", "in",
    "as", "on", "join", "left", "right", "inner", "outer", "group", "order",
    "by", "limit", "offset", "desc", "asc", "distinct", "having", "union",
    "all", "case", "when", "then", "else", "end", "insert", "into", "values",
    "update", "set", "delete", "returning", "conflict", "do", "nothing",
    "excluded", "coalesce", "nullif", "greatest", "least", "count", "sum",
    "max", "min", "avg", "now", "interval", "date_trunc", "to_char", "extract",
    "epoch", "cast", "int", "bigint", "text", "boolean", "numeric", "true",
    "false", "exists", "with", "over", "partition", "row_number", "public",
}


def load_schema(db: str) -> dict:
    sql = (
        "SELECT table_name || '|' || column_name "
        "FROM information_schema.columns WHERE table_schema='public'"
    )
    out = subprocess.run(
        ["sudo", "-u", "postgres", "psql", "-d", db, "-At", "-c", sql],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if out.returncode != 0:
        print(f"psql failed: {out.stderr[:300]}", file=sys.stderr)
        sys.exit(2)
    cols: dict[str, set] = {}
    for line in out.stdout.splitlines():
        if "|" in line:
            table, column = line.split("|", 1)
            cols.setdefault(table, set()).add(column)
    if not cols:
        print("REFUSED: no tables found -- wrong database?", file=sys.stderr)
        sys.exit(2)
    return cols


def sql_literals(src: str):
    """Yield string literals that begin a SQL statement."""
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src, re.S):
        body = m.group(1)
        if STATEMENT.match('"' + body):
            yield body


def check_file(path: pathlib.Path, cols: dict) -> list:
    problems = []
    text = path.read_text()

    for sql in sql_literals(text):
        # Which of our real tables does this statement touch?
        tables = [
            t
            for t in re.findall(
                r"\b(?:FROM|INTO|UPDATE)\s+(?:public\.)?([a-z_][a-z0-9_]*)", sql, re.I
            )
            if t in cols
        ]
        if not tables:
            continue

        known = set()
        for t in tables:
            known |= cols[t]

        # Verify the SELECT list and the INSERT column list -- the two places an
        # invented name actually lands.
        targets = []

        sel = re.match(r"\s*SELECT\s+(.*?)\s+FROM\s", sql, re.S | re.I)
        if sel:
            targets.append(sel.group(1))

        ins = re.search(r"INSERT\s+INTO\s+[a-z_.]+\s*\(([^)]*)\)", sql, re.I | re.S)
        if ins:
            targets.append(ins.group(1))

        for body in targets:
            for ident in re.findall(r"(?<![\w.'])([a-z_][a-z0-9_]*)(?![\w(])", body.lower()):
                if ident in SQL_KEYWORDS or len(ident) < 3:
                    continue
                if ident in known:
                    continue
                # Aliases defined in the same list are legitimate.
                if re.search(rf"\bAS\s+{re.escape(ident)}\b", sql, re.I):
                    continue
                problems.append((path.name, ident, ",".join(tables)))

    return problems


def main() -> int:
    src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC)
    db = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DB

    if not src.is_dir():
        print(f"REFUSED: source dir not found: {src}", file=sys.stderr)
        return 2

    cols = load_schema(db)
    print(f"loaded {len(cols)} tables from {db}")

    files = sorted(list(src.glob("*.rs")) + list(src.glob("bin/*.rs")))
    if not files:
        print(f"REFUSED: no .rs files under {src}", file=sys.stderr)
        return 2

    problems = []
    for f in files:
        problems.extend(check_file(f, cols))

    print(f"scanned {len(files)} source files")
    print()

    if problems:
        for name, ident, tables in problems:
            print(f"  {name}: column '{ident}' not in {tables}")
        print()
        print(f"{len(problems)} unknown column reference(s)")
        print("Each one fails at runtime with a driver message that the caller")
        print("will probably render as a misleading domain error.")
        return 1

    print("no unknown column references found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# check-bot-types.py

```python
#!/usr/bin/env python3
"""Compare every column the bot reads against its real SQL type.

tokio-postgres decodes by EXACT type: bool from an integer column, or i64 from an
int4 column, is a PANIC at "error deserializing column N" -- not a conversion.
Inside a handler that panic kills the whole process, which then looks like an
intermittently dead surface rather than a type bug.

Run against the live database before every deploy. Extend READS whenever a query
is added: the check is only as good as its list.

Exit 1 on any mismatch, so it can gate a deploy script.
"""
import subprocess
import sys

# (table, column, what the code reads it as)
READS = [
    ("discord_starboard_config", "enabled", "bool"),
    ("discord_starboard_config", "threshold", "i64"),
    ("discord_starboard_config", "bot_messages_allowed", "bool"),
    ("discord_levels", "xp", "i64"),
    ("discord_levels", "level", "i64"),
    ("discord_custom_commands", "is_embed", "bool"),
    ("discord_event_messages", "enabled", "bool"),
    ("discord_event_messages", "is_embed", "bool"),
    ("discord_event_messages", "dm_user", "bool"),
    ("discord_scheduled_messages", "is_embed", "bool"),
    ("discord_cases", "revoked", "i32"),
    ("discord_cases", "case_no", "i64"),
    ("discord_role_menus", "id", "i64"),
    ("discord_ticket_panels", "id", "i64"),
    ("discord_tickets", "ticket_no", "i64"),
    ("mc_player_minutes", "minute_ts", "text"),
]

DB = "vonix_bot"

SQL = """
SELECT table_name || '|' || column_name || '|' || data_type
FROM information_schema.columns
WHERE table_schema = 'public'
"""

# What each Rust target can actually decode. STRICT only: a bigint CAN be
# narrowed to i32 in some paths, but an integer can never be widened to i64, and
# that asymmetry is the whole bug.
STRICT = {
    "bool": {"boolean"},
    "i32": {"integer", "smallint"},
    "i64": {"bigint"},
    "text": {"text", "character varying"},
}


def main() -> int:
    out = subprocess.run(
        ["sudo", "-u", "postgres", "psql", "-d", DB, "-At", "-c", SQL],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if out.returncode != 0:
        print("psql failed:", out.stderr[:300], file=sys.stderr)
        return 1

    types = {}
    for line in out.stdout.splitlines():
        parts = line.split("|")
        if len(parts) == 3:
            types[(parts[0], parts[1])] = parts[2]

    bad = 0
    print(f"{'table.column':52s} {'sql type':10s} {'read as':8s} verdict")
    for table, col, read_as in READS:
        sql_type = types.get((table, col))
        if sql_type is None:
            print(f"{table + '.' + col:52s} {'MISSING':10s} {read_as:8s} SKIP")
            continue
        ok = sql_type in STRICT.get(read_as, set())
        if not ok:
            bad += 1
        print(
            f"{table + '.' + col:52s} {sql_type:10s} {read_as:8s} "
            + ("ok" if ok else "MISMATCH")
        )

    print()
    if bad:
        print(f"{bad} MISMATCH(ES) -- each one is a runtime panic waiting to fire")
        return 1
    print("all reads match their column types")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# csp_capability_probe.py

```python
#!/usr/bin/env python3
"""Measure what a strict CSP actually permits, instead of assuming.

Serves a probe page behind a given Content-Security-Policy and reports, per
mechanism, the computed colour that actually applied. The distinction that
matters most: `style=""` attributes are gated by style-src, but CSSOM writes
(`el.style.x = y`) and `setAttribute('style', ...)` are NOT — so a component
whose dynamic styling goes through the CSSOM needs no rewriting.

Usage:
    python3 csp_capability_probe.py                 # production policy
    python3 csp_capability_probe.py --port 8892

Then drive it with any headless browser:
    navigate http://127.0.0.1:<port>/ and read
    getComputedStyle(document.getElementById('<id>')).color

The page sets window.__probeResult itself when a browser has run the JS.
"""
from __future__ import annotations

import argparse
import http.server
import socketserver
import textwrap

PRODUCTION_CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; "
    "script-src 'self'; connect-src 'self'; font-src 'self'; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'; "
    "object-src 'none'"
)

PAGE = textwrap.dedent(
    """\
    <!doctype html>
    <html lang="en">
    <head>
    <meta charset="utf-8">
    <title>CSP capability probe</title>
    <style>
      /* external-vs-inline: this block is only honoured when 'unsafe-inline'
         is present or a nonce/hash matches. */
      #inline_style_el { color: rgb(1, 2, 3); }
    </style>
    </head>
    <body>
    <div id="inline_style_el">styled by an inline style element</div>
    <div id="style_attr" style="color: rgb(4, 5, 6);">styled by a style attribute</div>
    <div id="innerhtml_host"></div>
    <div id="cssom">styled by el.style (CSSOM)</div>
    <div id="setattr">styled by setAttribute('style')</div>
    <script src="/probe.js"></script>
    </body>
    </html>
    """
)

PROBE_JS = textwrap.dedent(
    """\
    // Style attribute injected through innerHTML — gated by style-src.
    document.getElementById('innerhtml_host').innerHTML =
      '<span id="innerhtml" style="color: rgb(7, 8, 9);">via innerHTML</span>';

    // CSSOM property write — NOT gated by style-src.
    document.getElementById('cssom').style.color = 'rgb(10, 11, 12)';

    // setAttribute('style') — also not gated.
    document.getElementById('setattr').setAttribute('style', 'color: rgb(13, 14, 15);');

    window.__probeResult = {
      inline_style_element: getComputedStyle(document.getElementById('inline_style_el')).color,
      style_attribute:      getComputedStyle(document.getElementById('style_attr')).color,
      innerhtml_style_attr: getComputedStyle(document.getElementById('innerhtml')).color,
      cssom_el_style:       getComputedStyle(document.getElementById('cssom')).color,
      setattr_style:        getComputedStyle(document.getElementById('setattr')).color
    };
    """
)

# Each expected value if the mechanism is PERMITTED.
EXPECTED = {
    "inline_style_element": "rgb(1, 2, 3)",
    "style_attribute": "rgb(4, 5, 6)",
    "innerhtml_style_attr": "rgb(7, 8, 9)",
    "cssom_el_style": "rgb(10, 11, 12)",
    "setattr_style": "rgb(13, 14, 15)",
}


def make_handler(csp: str):
    class H(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                body = PAGE.encode()
                ctype = "text/html; charset=utf-8"
            elif path == "/probe.js":
                body = PROBE_JS.encode()
                ctype = "application/javascript; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def end_headers(self):
            self.send_header("Content-Security-Policy", csp)
            super().end_headers()

        def log_message(self, *a):
            pass

    return H


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8892)
    ap.add_argument("--csp", default=PRODUCTION_CSP)
    args = ap.parse_args()

    socketserver.TCPServer.allow_reuse_address = True
    print(f"probe: http://127.0.0.1:{args.port}/")
    print("policy:", args.csp)
    print()
    print("Permitted mechanisms (expected if allowed):")
    for k, v in EXPECTED.items():
        print(f"  {k:24s} {v}")
    print()
    print("Read window.__probeResult in a headless browser, then compare:")
    print("  value == expected            -> permitted")
    print("  value == rgb(0, 0, 0)        -> blocked (style did not apply)")
    print()
    with socketserver.TCPServer(("127.0.0.1", args.port), make_handler(args.csp)) as s:
        s.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# probe-discord-path.py

```python
#!/usr/bin/env python3
"""Probe the Discord outbound path the way the SERVICE sees it.

Run this ON the host as the bot's user BEFORE suspecting your own code. If every
step here passes, the fault is in your handler, not in the credential, the
permissions, or Discord. If one step fails, it names the cause.

Steps: read token -> verify identity -> fetch channel -> post -> DELETE the post.

The delete matters: a probe message left in a member's ticket channel is itself a
defect. Always clean up.

Usage:
    probe-discord-path.py <channel_id>

Exit codes: 0 all steps passed, 1 a step failed (message names which).
"""
import json
import sys
import urllib.error
import urllib.request

ENV_PATHS = ["/etc/vonix-bot.env", "/etc/default/vonix-bot"]
API = "https://discord.com/api/v10"
# Discord returns a bare 403 for requests without a User-Agent, which looks
# exactly like a revoked token. Always send one.
UA = "DiscordBot (https://vonix.network, 1.0)"


def load_token():
    for path in ENV_PATHS:
        try:
            for line in open(path):
                if line.startswith("DISCORD_BOT_TOKEN="):
                    return line.split("=", 1)[1].strip()
        except FileNotFoundError:
            continue
    raise SystemExit(f"no DISCORD_BOT_TOKEN in any of {ENV_PATHS}")


def call(token, method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        headers={
            "Authorization": "Bot " + token,
            "User-Agent": UA,
            "Content-Type": "application/json",
        },
        method=method,
    )
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    channel_id = sys.argv[1]
    token = load_token()
    print(f"token: {len(token)} chars")

    try:
        me = call(token, "GET", "/users/@me")
        print(f"identity: {me['username']} {me['id']}")

        ch = call(token, "GET", f"/channels/{channel_id}")
        print(f"channel: #{ch.get('name')} type={ch.get('type')} guild={ch.get('guild_id')}")

        msg = call(token, "POST", f"/channels/{channel_id}/messages",
                   {"content": "Vonix path probe - deleting"})
        print(f"posted: {msg['id']}")

        call(token, "DELETE", f"/channels/{channel_id}/messages/{msg['id']}")
        print("deleted: probe removed")
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        print(f"FAILED HTTP {e.code}: {body}")
        return 1

    print("ALL STEPS PASSED - fault is in the application handler")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# send_embed_venary_verified.py

```python
#!/usr/bin/env python3
"""Venary-bot native Discord embed sender with target verification and exact read-back.

Same contract as the Hermes-credential sender in the `discord-direct-embed-send` skill, but the
credential is the in-house Venary bot token held by venary.service:

    /var/www/VenaryService/data/config.json -> discord.botToken

Use this when the target guild is served by the Venary bot application (1397443792361099396)
rather than by the Hermes bot. A bot that is not a member of the target guild cannot post there,
so pick the credential by which bot serves the guild.

Token is read in-process and never printed, logged, or written to evidence. Fixed base URL and
fixed routes only. A POST is not completion: the message is re-GET and compared field by field.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://discord.com/api/v10"
CONFIG_PATH = Path("/var/www/VenaryService/data/config.json")


# --- multi-embed support (applied) ---
def stop(message: str) -> None:
    raise SystemExit(f"BLOCKED: {message}")


def token() -> str:
    try:
        mode = stat.S_IMODE(CONFIG_PATH.stat().st_mode)
        if mode & 0o077:
            stop("credential store permissions are too broad")
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        stop("credential store unavailable")
    value = str(cfg.get("discord", {}).get("botToken", "")).strip()
    if not value or value.startswith("${"):
        stop("Discord bot token unavailable")
    return value


def request(method: str, route: str, bearer: str, body: dict | None = None) -> dict | list:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {
        "Authorization": f"Bot {bearer}",
        "Accept": "application/json",
        "User-Agent": "Vonix-Oro-Discord-Embed-Sender/1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{route}", data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as response:
            return json.loads(response.read(1_100_000).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"DISCORD_HTTP_ERROR status={exc.code} route={route}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise SystemExit(f"DISCORD_NETWORK_OR_RESPONSE_ERROR route={route}") from None


def candidate(path: Path) -> tuple[dict, str]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        stop("candidate unreadable")
    if isinstance(value, list):
        # Multi-embed candidate: validate each embed, hash the whole list.
        if not value:
            stop("candidate array is empty")
        if len(value) > 10:
            stop("candidate exceeds Discord's 10-embed limit")
        for index, embed in enumerate(value):
            if not isinstance(embed, dict):
                stop(f"candidate embed {index} is not an object")
            _validate_embed(embed, index)
        canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return value, hashlib.sha256(canonical).hexdigest()
    if not isinstance(value, dict):
        stop("candidate must be a bare embed object or an array of embeds")
    _validate_embed(value, 0)
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return value, hashlib.sha256(canonical).hexdigest()


def _validate_embed(value: dict, index: int = 0) -> None:
    """Bound-check one embed object (title/description/fields/footer totals)."""
    title = value.get("title", "")
    description = value.get("description", "")
    fields = value.get("fields") or []
    footer = value.get("footer") or {}
    if not isinstance(title, str) or not isinstance(description, str) or not isinstance(fields, list):
        stop("candidate text or fields invalid")
    if len(title) > 256 or len(description) > 4096 or len(fields) > 25:
        stop("candidate exceeds Discord bounds")
    total = len(title) + len(description)
    if isinstance(footer, dict):
        footer_text = footer.get("text", "")
        if not isinstance(footer_text, str) or len(footer_text) > 2048:
            stop("footer exceeds Discord bounds")
        total += len(footer_text)
    else:
        stop("footer must be an object")
    for field in fields:
        if not isinstance(field, dict):
            stop("field must be an object")
        name, body = field.get("name", ""), field.get("value", "")
        if not isinstance(name, str) or not isinstance(body, str) or len(name) > 256 or len(body) > 1024:
            stop("field exceeds Discord bounds")
        total += len(name) + len(body)
    if total > 6000:
        stop("candidate exceeds total embed text bound")


def matches_one(candidate_value: dict, actual: dict) -> bool:
    for key, expected in candidate_value.items():
        if key == "fields":
            expected_fields = expected or []
            actual_fields = actual.get("fields") or []
            if len(expected_fields) != len(actual_fields):
                return False
            for left, right in zip(expected_fields, actual_fields):
                for field_key, field_value in left.items():
                    if right.get(field_key) != field_value:
                        return False
        elif actual.get(key) != expected:
            return False
    return True


def matches(candidate_value, actual: dict) -> bool:
    """Accept a bare embed dict or a list; require exact ordered equality."""
    if isinstance(candidate_value, list):
        if not isinstance(actual, list) or len(actual) != len(candidate_value):
            return False
        return all(matches_one(c, a) for c, a in zip(candidate_value, actual))
    return matches_one(candidate_value, actual)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--guild-id", required=True)
    parser.add_argument("--channel-id", required=True)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--expect-bot-id", default="1397443792361099396",
                        help="expected authenticated bot application id")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--expect-duplicate", action="store_true",
                        help="treat ALREADY_PRESENT as success instead of a stop")
    args = parser.parse_args()
    if not args.guild_id.isdigit() or not args.channel_id.isdigit():
        stop("guild and channel IDs must be snowflakes")
    embed, digest = candidate(args.candidate)
    bearer = token()

    channel = request("GET", f"/channels/{args.channel_id}", bearer)
    if not isinstance(channel, dict) or str(channel.get("id")) != args.channel_id:
        stop("target channel identity mismatch")
    if str(channel.get("guild_id")) != args.guild_id:
        stop("target channel guild mismatch")

    me = request("GET", "/users/@me", bearer)
    if not isinstance(me, dict) or not me.get("bot") or not isinstance(me.get("id"), str):
        stop("authenticated principal is not a bot")
    bot_id = me["id"]
    if args.expect_bot_id and bot_id != args.expect_bot_id:
        stop("authenticated bot identity is not the expected application")

    # Prove the sending bot is actually a member of the target guild.
    guilds = request("GET", "/users/@me/guilds", bearer)
    if not isinstance(guilds, list) or args.guild_id not in {str(g.get("id")) for g in guilds if isinstance(g, dict)}:
        stop("sending bot is not a member of the target guild")

    if args.dry_run:
        print(json.dumps({
            "status": "DRY_RUN_OK",
            "guild_id": args.guild_id,
            "channel_id": args.channel_id,
            "channel_name": channel.get("name"),
            "channel_type": channel.get("type"),
            "bot_id": bot_id,
            "bot_username": me.get("username"),
            "candidate_sha256": digest,
            "embed_count": len(embed) if isinstance(embed, list) else 1,
            "embed_text_total": sum(
                len(e.get("title", "")) + len(e.get("description", ""))
                + sum(len(f.get("name", "")) + len(f.get("value", "")) for f in e.get("fields") or [])
                + len((e.get("footer") or {}).get("text", ""))
                for e in (embed if isinstance(embed, list) else [embed])
            ),
            "effects": "NOT_PERFORMED",
        }, ensure_ascii=False, separators=(",", ":")))
        return

    query = urllib.parse.urlencode({"limit": "20"})
    recent = request("GET", f"/channels/{args.channel_id}/messages?{query}", bearer)
    if isinstance(recent, list):
        for message in recent:
            if not isinstance(message, dict) or str(message.get("author", {}).get("id")) != bot_id:
                continue
            embeds = message.get("embeds") or []
            if embeds and matches(embed, embeds):
                message_id = str(message.get("id"))
                result = {
                    "status": "ALREADY_PRESENT",
                    "guild_id": args.guild_id,
                    "channel_id": args.channel_id,
                    "message_id": message_id,
                    "candidate_sha256": digest,
                    "message_url": f"https://discord.com/channels/{args.guild_id}/{args.channel_id}/{message_id}",
                }
                if args.expect_duplicate:
                    print(json.dumps(result, separators=(",", ":")))
                    return
                stop("an identical bot-authored embed already exists in this channel")

    posted = request("POST", f"/channels/{args.channel_id}/messages", bearer, {
        "content": "",
        "embeds": embed if isinstance(embed, list) else [embed],
        "allowed_mentions": {"parse": []},
    })
    if not isinstance(posted, dict):
        stop("POST returned an invalid message object")
    message_id = posted.get("id")
    if not isinstance(message_id, str) or str(posted.get("channel_id")) != args.channel_id or not posted.get("embeds"):
        stop("POST did not return a rendered embed")

    readback = request("GET", f"/channels/{args.channel_id}/messages/{message_id}", bearer)
    embeds = readback.get("embeds") if isinstance(readback, dict) else None
    if (
        not isinstance(readback, dict)
        or str(readback.get("id")) != message_id
        or str(readback.get("channel_id")) != args.channel_id
        or str(readback.get("author", {}).get("id")) != bot_id
        or not embeds
        or not matches(embed, embeds)
    ):
        stop("exact message read-back mismatch")

    print(json.dumps({
        "status": "SENT_AND_VERIFIED",
        "guild_id": args.guild_id,
        "channel_id": args.channel_id,
        "message_id": message_id,
        "candidate_sha256": digest,
        "message_url": f"https://discord.com/channels/{args.guild_id}/{args.channel_id}/{message_id}",
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()
```

# voice_occupancy_probe.py

```python
#!/usr/bin/env python3
"""Read-only live voice occupancy probe for a Discord guild.

Opens a short-lived gateway session with only `guilds` + `voice_states` intents,
lets GUILD_CREATE settle, prints every occupied voice/stage channel with its
members, then disconnects. Sends no messages, joins no voice, writes nothing.

Usage:
    python3 voice_occupancy_probe.py <guild_id> [--env PATH] [--settle SECONDS]

Token resolution: DISCORD_BOT_TOKEN from --env (default: the Hermes profile .env),
falling back to the environment variable of the same name. Only the token
*filename* is ever printed, never the value.
"""
import argparse
import asyncio
import os
import sys

DEFAULT_ENV = os.path.expanduser("~/.hermes/profile/.env")


def load_token(path):
    token = None
    try:
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("DISCORD_BOT_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    except FileNotFoundError:
        pass
    if not token:
        token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        sys.exit("no DISCORD_BOT_TOKEN in %s or environment" % path)
    return token


async def probe(guild_id, token, settle):
    import discord

    intents = discord.Intents.none()
    intents.guilds = True
    intents.voice_states = True

    class Probe(discord.Client):
        async def on_ready(self):
            print("READY as", self.user)
            guild = self.get_guild(guild_id)
            if guild is None:
                print("guild not in cache — is the bot a member?")
                await self.close()
                return
            await asyncio.sleep(settle)  # let GUILD_CREATE voice states arrive
            rows = []
            for ch in guild.voice_channels:
                members = list(ch.members)
                if members:
                    rows.append((ch.id, ch.name,
                                 ch.category.name if ch.category else None, members))
            print("\noccupied voice channels in %s (%d):" % (guild.name, guild.id))
            for ch_id, name, cat, members in rows:
                print("  %s [%s] %s" % (ch_id, cat or "-", name))
                for m in members:
                    print("      %s %s (%s)" % (m.id, m.display_name, "BOT" if m.bot else "user"))
            if not rows:
                print("  none")
            await self.close()

    async with Probe(intents=intents) as client:
        try:
            await asyncio.wait_for(client.start(token), timeout=45)
        except asyncio.TimeoutError:
            print("timeout waiting for READY")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guild_id", type=int)
    ap.add_argument("--env", default=DEFAULT_ENV)
    ap.add_argument("--settle", type=float, default=3.0)
    args = ap.parse_args()
    asyncio.run(probe(args.guild_id, load_token(args.env), args.settle))


if __name__ == "__main__":
    main()
```

# honeypot-warning-embed.json

```json
{
  "title": "⚠️ Do not send messages here",
  "description": "This channel is a **honeypot trap**. It exists to catch compromised accounts and raid bots, which post in every channel they can see — this one included.\n\n**Any message posted here by a human account triggers an automatic softban** (immediate ban + unban with a 24-hour message wipe). There is no warning period and no prompt.",
  "color": 15548997,
  "fields": [
    {
      "name": "🤖 Bots",
      "value": "Bot accounts are ignored by the trap.",
      "inline": true
    },
    {
      "name": "👑 Guild owner",
      "value": "Permanently immune — never actioned.",
      "inline": true
    },
    {
      "name": "🛡️ Staff",
      "value": "**Not** exempt by default. A compromised staff account is exactly what this trap is for, so do not test it here.",
      "inline": false
    },
    {
      "name": "✅ Where to go instead",
      "value": "Use <#REPLACE_WITH_TICKET_OR_SUPPORT_CHANNEL_ID> for support or <#REPLACE_WITH_GENERAL_CHANNEL_ID> for general chat.",
      "inline": false
    }
  ],
  "footer": {
    "text": "Vonix Community · automated security"
  }
}
```
