#!/usr/bin/env python3
"""Token-safe plain-text Discord announcement sender with one-or-more role pings.

Covers the gap neither sibling covers:
  * scripts/send_embed_verified.py always posts content="" + one embed (cannot ping);
  * discord-management/scripts/discord_rest_effector.py send-text supports only
    --mention-everyone (no role ping).

Reads DISCORD_BOT_TOKEN by NAME only from the active profile env (HERMES_ENV_FILE
when set, else ~/.hermes/profiles/<profile>/.env, else ~/.hermes/.env). Never
prints, hashes, or persists the token.

Usage:
  python3 send_text_role_ping.py \
    --guild-id <gid> --channel-id <cid> \
    --content-file /abs/announcement.txt \
    --role-id <role_id> [--role-id <role_id> ...]

The role token(s) `<@&ROLE_ID>` MUST already be in the content body: `allowed_mentions`
authorizes a ping, it never creates one. The script refuses when a --role-id has no
matching token in the body.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://discord.com/api/v10"
UA = "Vonix-Hermes-Discord-Text-Sender/1.0"


def stop(msg: str):
    raise SystemExit(f"BLOCKED: {msg}")


def env_candidates() -> list[Path]:
    explicit = os.environ.get("HERMES_ENV_FILE")
    out = [Path(explicit)] if explicit else []
    profile = os.environ.get("HERMES_PROFILE")
    if profile:
        out.append(Path.home() / ".hermes" / "profiles" / profile / ".env")
    out.append(Path.home() / ".hermes" / ".env")
    return out


def token() -> str:
    for path in env_candidates():
        try:
            if stat.S_IMODE(path.stat().st_mode) & 0o077:
                stop(f"secret store permissions are too broad: {path.name}")
            lines = path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            continue
        except OSError:
            stop("secret store unavailable")
        for raw in lines:
            line = raw.strip()
            if line.startswith("DISCORD_BOT_TOKEN="):
                value = line.split("=", 1)[1].strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                if value and not value.startswith("${"):
                    return value
    stop("Discord bot token unavailable in any candidate env file")


def request(method: str, route: str, bearer: str, body=None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": f"Bot {bearer}", "Accept": "application/json", "User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{route}", data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as resp:
            raw = resp.read(2_000_000)
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise SystemExit(f"DISCORD_HTTP_ERROR status={exc.code} route={route} detail={detail}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise SystemExit(f"DISCORD_NETWORK_OR_RESPONSE_ERROR route={route}") from None


def norm(text: str) -> str:
    return (text or "").replace("\r\n", "\n").rstrip("\n")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--guild-id", required=True)
    p.add_argument("--channel-id", required=True)
    p.add_argument("--content-file", required=True, type=Path)
    p.add_argument("--role-id", action="append", default=[],
                   help="role snowflake to ping; the <@&ID> token must be in the body")
    p.add_argument("--mention-everyone", action="store_true",
                   help="owner-requested @everyone; body must also contain @everyone")
    args = p.parse_args()

    for value in (args.guild_id, args.channel_id, *args.role_id):
        if not value.isdigit():
            stop("guild, channel and role IDs must be snowflakes")

    raw = args.content_file.read_bytes()
    content = norm(raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    if not content:
        stop("content file is empty")
    if len(content) > 2000:
        stop(f"content exceeds Discord's 2000-character limit: {len(content)}")

    for role_id in args.role_id:
        if f"<@&{role_id}>" not in content:
            stop(f"role token <@&{role_id}> missing from body (allowed_mentions only authorizes)")
    if args.mention_everyone and "@everyone" not in content:
        stop("--mention-everyone passed but body has no @everyone token")
    if not args.mention_everyone and "@everyone" in content:
        stop("body contains @everyone but --mention-everyone was not passed")

    bearer = token()
    channel = request("GET", f"/channels/{args.channel_id}", bearer)
    if str(channel.get("id")) != args.channel_id or str(channel.get("guild_id")) != args.guild_id:
        stop("channel/guild identity mismatch")
    me = request("GET", "/users/@me", bearer)
    if not isinstance(me, dict) or not me.get("bot") or not isinstance(me.get("id"), str):
        stop("authenticated principal is not a bot")
    bot_id = me["id"]

    recent = request("GET", f"/channels/{args.channel_id}/messages?limit=50", bearer)
    if isinstance(recent, list):
        for message in recent:
            if str((message.get("author") or {}).get("id")) != bot_id:
                continue
            if norm(message.get("content") or "") == content:
                print(json.dumps({"status": "ALREADY_PRESENT", "message_id": message["id"],
                                  "candidate_sha256": digest,
                                  "mention_roles": message.get("mention_roles")}, separators=(",", ":")))
                return

    payload = {
        "content": content,
        "allowed_mentions": {"parse": [], "roles": list(args.role_id), "users": []},
    }
    if args.mention_everyone:
        payload["allowed_mentions"]["parse"] = ["everyone"]
    posted = request("POST", f"/channels/{args.channel_id}/messages", bearer, payload)
    mid = posted.get("id")
    if not isinstance(mid, str):
        stop("POST returned no message id")

    back = request("GET", f"/channels/{args.channel_id}/messages/{mid}", bearer)
    got_roles = [str(r) for r in (back.get("mention_roles") or [])]
    ok = (
        str(back.get("channel_id")) == args.channel_id
        and str((back.get("author") or {}).get("id")) == bot_id
        and norm(back.get("content") or "") == content
        and all(r in got_roles for r in args.role_id)
        and bool(back.get("mention_everyone")) == bool(args.mention_everyone)
    )
    print(json.dumps({
        "status": "SENT_AND_VERIFIED" if ok else "READBACK_MISMATCH",
        "guild_id": args.guild_id,
        "channel_id": back.get("channel_id"),
        "message_id": mid,
        "author": (back.get("author") or {}).get("username"),
        "candidate_sha256": digest,
        "chars": len(content),
        "mention_roles": back.get("mention_roles"),
        "mention_everyone": bool(back.get("mention_everyone")),
        "url": f"https://discord.com/channels/{args.guild_id}/{args.channel_id}/{mid}",
    }, ensure_ascii=False, separators=(",", ":")))
    if not ok:
        sys.exit(2)


if __name__ == "__main__":
    main()
