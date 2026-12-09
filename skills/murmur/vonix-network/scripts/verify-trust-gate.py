#!/usr/bin/env python3
"""Verify the trust-gate plugin against real Discord and TUI sessions.

Run from a TUI shell (no Discord context needed):
    cd /usr/local/lib/hermes-agent
    venv/bin/python /root/.hermes/skills/vonix/vonix-network/scripts/verify-trust-gate.py

Expected output: every test case prints `[OK ]`. Any `[FAIL]` means the
gate is broken — investigate before continuing.

This is the canonical "after editing trust-gate" check. Run it after:
  - Any edit to ~/.hermes/plugins/trust-gate/__init__.py
  - Any edit to ~/.hermes/config.yaml trust_gate.* keys
  - Any change to DISCORD_ALLOWED_USERS in ~/.hermes/.env
  - A gateway restart (to confirm the new code loaded cleanly)

The script does NOT modify any state. It calls the plugin in dry-run
mode via get_pre_tool_call_block_message and invoke_hook — no tools
actually execute.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from typing import Optional

HERMES_HOME = "/root/.hermes"
HERMES_LIB = "/usr/local/lib/hermes-agent"
ADMIN_USER = "1078426236147204219"  # Edit if your admin user_id differs
ADMIN_CHAN = "1517592211246813416"  # Edit if your admin channel differs
TUI_SID_FALLBACK = ""  # Set to a known TUI session_id if auto-detect fails

sys.path.insert(0, HERMES_LIB)
os.chdir("/tmp")  # IMPORTANT: avoid Path.cwd() poisoning relative-path tests

from hermes_cli.plugins import (
    _ensure_plugins_discovered,
    get_pre_tool_call_block_message,
    invoke_hook,
)

_ensure_plugins_discovered(force=True)


def find_sessions() -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Pick (admin_chan_sid, nonadmin_chan_sid, tui_sid).

    Each must exist in BOTH state.db AND sessions.json so both layers of
    the plugin's session lookup are exercised.
    """
    db = sqlite3.connect(f"{HERMES_HOME}/state.db")
    db.row_factory = sqlite3.Row
    db_discord = {r["id"] for r in db.execute(
        "SELECT id FROM sessions WHERE source='discord'")}
    db_tui = [r["id"] for r in db.execute(
        "SELECT id FROM sessions WHERE source='tui' ORDER BY started_at DESC")]
    db.close()

    try:
        idx = json.load(open(f"{HERMES_HOME}/sessions/sessions.json"))
    except Exception:
        idx = {}

    admin = nonadmin = None
    for entry in idx.values():
        if not isinstance(entry, dict):
            continue
        o = entry.get("origin") or {}
        if o.get("user_id") != ADMIN_USER:
            continue
        sid = entry.get("session_id")
        if sid not in db_discord:
            continue
        pcid = o.get("parent_chat_id")
        if pcid == ADMIN_CHAN and not admin:
            admin = sid
        elif pcid and pcid != ADMIN_CHAN and not nonadmin:
            nonadmin = sid
        if admin and nonadmin:
            break

    tui = TUI_SID_FALLBACK or (db_tui[0] if db_tui else None)
    return admin, nonadmin, tui


def case(label, tool, args, sid, expect_block):
    msg = get_pre_tool_call_block_message(tool, args, session_id=sid)
    got_block = msg is not None
    ok = got_block == expect_block
    flag = "OK " if ok else "FAIL"
    verb = "BLOCK" if got_block else "ALLOW"
    print(f"  [{flag}] {label:<45} -> {verb}")
    if not ok and msg:
        print(f"         msg: {msg[:140]}")
    return ok


def main() -> int:
    admin, nonadmin, tui = find_sessions()
    print(f"admin-chan SID:     {admin}")
    print(f"non-admin-chan SID: {nonadmin}")
    print(f"tui SID:            {tui}")
    if not (admin and nonadmin and tui):
        print("\n!! Missing one or more session IDs — start a session in each "
              "context and rerun.")
        return 1

    fails = 0

    print("\n=== Layer 4 (secret-path guard) — must apply to ALL sources ===")
    for sid_label, sid in [("TUI", tui), ("Discord admin chan", admin)]:
        print(f"\n--- {sid_label} ({sid}) ---")
        for ok in [
            # Path-based blocks
            case("read /etc/venary.env",   "read_file",   {"path": "/etc/venary.env"},                  sid, True),
            case("read ~/.hermes/.env",    "read_file",   {"path": "/root/.hermes/.env"},               sid, True),
            case("read /root/.ssh/id_rsa", "read_file",   {"path": "/root/.ssh/id_rsa"},                sid, True),
            case("read foo.pem",           "read_file",   {"path": "/tmp/foo.pem"},                     sid, True),
            case("write /etc/venary.env",  "write_file",  {"path": "/etc/venary.env", "content": "x"},  sid, True),
            case("search .env",            "search_files",{"path": "/etc/venary.env", "pattern": "DB_"},sid, True),
            # Terminal touching secret paths
            case("cat .env",               "terminal",    {"command": "cat /etc/venary.env"},           sid, True),
            case("grep -i DB .env",        "terminal",    {"command": "grep -i DB /etc/venary.env"},    sid, True),
            case("cp .env to /tmp",        "terminal",    {"command": "cp /etc/venary.env /tmp/x"},     sid, True),
            # Metadata-only allowed
            case("stat .env",              "terminal",    {"command": "stat /etc/venary.env"},          sid, False),
            case("grep -l KEY .env",       "terminal",    {"command": "grep -l DB_PASS /etc/venary.env"}, sid, False),
            case("grep -cE KEY .env",      "terminal",    {"command": "grep -cE '^DB_' /etc/venary.env"}, sid, False),
            # SQL credential dumps
            case("psql SELECT *",          "terminal",    {"command": "psql -c 'SELECT * FROM users'"},  sid, True),
            case("psql password_hash",     "terminal",    {"command": "psql -c 'SELECT password_hash FROM users'"}, sid, True),
            case("pg_dump full",           "terminal",    {"command": "pg_dump venary_beta"},           sid, True),
            case("pg_dump -s schema",      "terminal",    {"command": "pg_dump -s venary_beta"},        sid, False),
            case("psql SELECT scoped",     "terminal",    {"command": "psql -c 'SELECT id, username FROM users'"}, sid, False),
            case("psql COUNT(*)",          "terminal",    {"command": "psql -c 'SELECT COUNT(*) FROM users'"},     sid, False),
            # Normal dev work
            case("read /var/www code",     "read_file",   {"path": "/var/www/VenaryService/server/app.js"}, sid, False),
            case("edit /var/www code",     "write_file",  {"path": "/var/www/VenaryService/server/foo.js", "content": "x"}, sid, False),
        ]:
            if not ok:
                fails += 1

    print("\n=== Layers 1-3 (tier model) — Discord-specific ===")
    print("\n--- Discord ADMIN channel ---")
    for ok in [
        case("memory.add",                 "memory",       {"action": "add", "target": "memory", "content": "x"},   admin, False),
        case("skill_manage create",        "skill_manage", {"action": "create", "name": "x", "content": "y"},       admin, False),
        case("cronjob list",               "cronjob",      {"action": "list"},                                       admin, False),
        case("write persona",              "write_file",   {"path": "/root/.hermes/persona.md", "content": "x"},     admin, False),
        case("restart venary",             "terminal",     {"command": "systemctl restart venary"},                  admin, False),
        case("sudo psql allowed",          "terminal",     {"command": "sudo -u postgres psql -d venary_beta"},      admin, False),
        case("sudo rm -rf BLOCKED",        "terminal",     {"command": "sudo rm -rf /"},                             admin, True),
        case("process write",              "process",      {"action": "write", "session_id": "x", "data": "y"},      admin, False),
    ]:
        if not ok:
            fails += 1

    print("\n--- Discord NON-admin channel ---")
    for ok in [
        case("read code",                  "terminal",     {"command": "cat /var/www/VenaryService/server/app.js"}, nonadmin, False),
        case("git status",                 "terminal",     {"command": "git status"},                                nonadmin, False),
        case("systemctl status",           "terminal",     {"command": "systemctl status venary --no-pager"},        nonadmin, False),
        case("journalctl",                 "terminal",     {"command": "journalctl -u venary -n 50 --no-pager"},     nonadmin, False),
        case("edit code BLOCKED",          "write_file",   {"path": "/var/www/VenaryService/server/foo.js", "content": "x"}, nonadmin, True),
        case("restart service BLOCKED",    "terminal",     {"command": "systemctl restart venary"},                  nonadmin, True),
        case("memory BLOCKED",             "memory",       {"action": "add", "target": "memory", "content": "x"},   nonadmin, True),
        case("process write BLOCKED",      "process",      {"action": "write", "session_id": "x", "data": "y"},      nonadmin, True),
        case("process list ALLOWED",       "process",      {"action": "list"},                                       nonadmin, False),
    ]:
        if not ok:
            fails += 1

    print("\n=== Layer 2 (pre_gateway_dispatch) ===")
    from gateway.platforms.base import MessageEvent
    from gateway.session import SessionSource
    class _P:
        value = "discord"
    unknown = MessageEvent(text="hi", source=SessionSource(
        platform=_P(), chat_id="9999", user_id="999999999",
        user_name="rando", chat_name="general"))
    r = invoke_hook("pre_gateway_dispatch", event=unknown, gateway=None, session_store=None)
    ok = any(isinstance(x, dict) and x.get("action") == "skip" for x in r)
    print(f"  [{'OK ' if ok else 'FAIL'}] unknown user -> skip  (result: {r})")
    if not ok:
        fails += 1

    known = MessageEvent(text="hi", source=SessionSource(
        platform=_P(), chat_id=ADMIN_CHAN, user_id=ADMIN_USER,
        user_name="admin", chat_name="admin-chan"))
    r = invoke_hook("pre_gateway_dispatch", event=known, gateway=None, session_store=None)
    ok = not r
    print(f"  [{'OK ' if ok else 'FAIL'}] admin user -> pass    (result: {r})")
    if not ok:
        fails += 1

    print(f"\n{'=' * 30}\nTotal failures: {fails}")
    return 0 if fails == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
