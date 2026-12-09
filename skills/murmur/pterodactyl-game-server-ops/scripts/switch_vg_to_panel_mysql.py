#!/usr/bin/env python3
"""Switch VonixGuardian from SQLite to the existing Pterodactyl panel MySQL DB.

Prints metadata only. Never prints passwords, JDBC URLs, or API keys.
Default is dry-run. Pass --apply to write. Pass --start only with owner authority.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from typing import Any

sys.path.insert(0, "/root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts")
import pterolib as p  # noqa: E402

CFG_PATH = "/config/vonixguardian/config.json"
JDBC_QS = (
    "useSSL=false&allowPublicKeyRetrieval=true&autoReconnect=true"
    "&characterEncoding=utf8&useUnicode=true&serverTimezone=UTC"
)


def _fail(msg: str, code: int = 2) -> None:
    print(f"STATUS FAIL\nERROR {msg}")
    raise SystemExit(code)


def _find_server(sid: str):
    for panel in p.discover_panels():
        for srv in p.list_servers(panel):
            if srv.id == sid:
                return panel, srv
    _fail(f"server {sid} not found on any configured panel")


def _db_password(attrs: dict[str, Any]) -> str | None:
    rel = attrs.get("relationships") or {}
    return ((rel.get("password") or {}).get("attributes") or {}).get("password")


def _db_meta(attrs: dict[str, Any]) -> dict[str, Any]:
    host = attrs.get("host") if isinstance(attrs.get("host"), dict) else {}
    return {
        "id": attrs.get("id"),
        "name": attrs.get("name"),
        "username": attrs.get("username"),
        "host": host.get("address"),
        "port": host.get("port") or 3306,
        "connections_from": attrs.get("connections_from"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server-id", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--start", action="store_true")
    ap.add_argument("--create-if-missing", action="store_true")
    ap.add_argument("--remote", default="")
    args = ap.parse_args()

    if args.server_id in p.EXCLUDED_SERVER_IDS:
        _fail(f"{args.server_id} is excluded")

    panel, srv = _find_server(args.server_id)
    util = p.api_get(panel, f"servers/{args.server_id}/resources")
    state = (util.get("attributes") or {}).get("current_state")
    text, err = p.api_get_text(panel, args.server_id, CFG_PATH)
    if err:
        _fail(f"config read failed: {err}")
    try:
        cfg = json.loads(text)
    except json.JSONDecodeError as e:
        _fail(f"config is not JSON: {e}")

    db = cfg.get("database") if isinstance(cfg.get("database"), dict) else {}
    print(f"SERVER {srv.name} {srv.id} panel={panel.name}")
    print(f"STATE {state}")
    print(f"PRE_TYPE {db.get('type')} FILE_SET={db.get('file') is not None}")

    inc = p.api_get(panel, f"servers/{args.server_id}/databases?include=password")
    if inc.get("_error"):
        _fail(f"database list failed: {inc.get('_error')}")
    rows = [d.get("attributes", {}) for d in (inc.get("data") or [])]
    print(f"DB_COUNT {len(rows)}")
    if len(rows) > 1:
        _fail("multiple panel databases exist; pick one before applying")

    created = False
    rotated = False
    if not rows:
        if not args.apply or not args.create_if_missing:
            print("DB_ACTION would_create (pass --create-if-missing --remote <acl> --apply)")
            print("STATUS DRY_RUN" if not args.apply else "STATUS BLOCKED")
            return 0 if not args.apply else 2
        if not args.remote or args.remote in {"127.0.0.1", "%"}:
            _fail("refusing create: pass --remote <wings public IP>, never 127.0.0.1 or %")
        ok, created_attrs = p.create_database(panel, args.server_id, "vonix_guardian", remote=args.remote)
        if not ok:
            _fail(f"create_database failed: {created_attrs}")
        rows = [created_attrs]
        created = True

    meta = _db_meta(rows[0])
    password = _db_password(rows[0])
    if not password and args.apply:
        ok, rotated_attrs = p.rotate_database_password(panel, args.server_id, meta["id"])
        if not ok:
            _fail(f"rotate-password failed: {rotated_attrs}")
        meta = _db_meta(rotated_attrs)
        password = _db_password(rotated_attrs)
        rotated = True
    if not all([meta.get("host"), meta.get("name"), meta.get("username")]) or (args.apply and not password):
        _fail("incomplete panel database credentials")

    print(
        "DB_META "
        f"id={meta.get('id')} name={meta.get('name')} user={meta.get('username')} "
        f"host_set={bool(meta.get('host'))} port={meta.get('port')} "
        f"acl={meta.get('connections_from')} pw_len={len(password or '')} "
        f"created={created} rotated={rotated}"
    )

    jdbc = (
        f"jdbc:mysql://{meta['host']}:{meta['port']}/{meta['name']}?{JDBC_QS}"
    )
    new_cfg = copy.deepcopy(cfg)
    new_cfg.setdefault("database", {})
    new_cfg["database"]["type"] = "mysql"
    new_cfg["database"]["file"] = None
    new_cfg["database"]["jdbcUrl"] = jdbc
    new_cfg["database"]["user"] = meta["username"]
    new_cfg["database"]["password"] = password or ""

    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    backup = f"/config/vonixguardian/config.json.bak-pre-mysql-{ts}"
    if not args.apply:
        print("WOULD_BACKUP", backup)
        print("WOULD_WRITE type=mysql file=null user_set=True jdbc_db=" + str(meta["name"]))
        print("STATUS DRY_RUN")
        return 0

    ok, msg = p.write_file(panel, args.server_id, backup, text)
    if not ok:
        _fail(f"backup write failed: {msg}")
    ok, msg = p.write_file(panel, args.server_id, CFG_PATH, json.dumps(new_cfg, indent=2) + "\n")
    if not ok:
        _fail(f"config write failed: {msg}")

    rb, rberr = p.api_get_text(panel, args.server_id, CFG_PATH)
    if rberr:
        _fail(f"read-back failed: {rberr}")
    got = json.loads(rb)
    gdb = got.get("database") or {}
    checks = {
        "type_mysql": gdb.get("type") == "mysql",
        "file_null": gdb.get("file") is None,
        "user_match": gdb.get("user") == meta["username"],
        "pw_match": gdb.get("password") == password,
        "jdbc_db_match": str(meta["name"]) in str(gdb.get("jdbcUrl") or ""),
        "salt_preserved": (got.get("privacy") or {}).get("salt") == (cfg.get("privacy") or {}).get("salt"),
        "actions_preserved": got.get("actions") == cfg.get("actions"),
        "queue_preserved": got.get("queue") == cfg.get("queue"),
    }
    print("READBACK", " ".join(f"{k}={v}" for k, v in checks.items()))
    print("BACKUP", backup)
    print("CFG_TYPE", gdb.get("type"))
    if not all(checks.values()):
        _fail("read-back checks failed")

    if args.start:
        signal = "restart" if state == "running" else "start"
        ok, msg = p.power_action(panel, args.server_id, signal)
        print("POWER", ok, signal)
        if not ok:
            _fail(f"power {signal} failed: {msg}")

    print("STATUS PASS")
    print("NOTE SQLite history was not migrated. Verify boot lines before announcing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
