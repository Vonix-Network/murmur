#!/usr/bin/env python3
"""Token-safe Discord embed POST with target verification and exact read-back."""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://discord.com/api/v10"
ENV_PATH = Path("/root/.hermes/.env")


def stop(message: str) -> None:
    raise SystemExit(f"BLOCKED: {message}")


def token() -> str:
    try:
        mode = stat.S_IMODE(ENV_PATH.stat().st_mode)
        if mode & 0o077:
            stop("secret store permissions are too broad")
        lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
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
    stop("Discord bot token unavailable")


def request(method: str, route: str, bearer: str, body: dict | None = None) -> dict | list:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {
        "Authorization": f"Bot {bearer}",
        "Accept": "application/json",
        "User-Agent": "Vonix-Hermes-Discord-Embed-Sender/1.0",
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
    if not isinstance(value, dict):
        stop("candidate must be a bare embed object")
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
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return value, hashlib.sha256(canonical).hexdigest()


def matches(candidate_value: dict, actual: dict) -> bool:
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--guild-id", required=True)
    parser.add_argument("--channel-id", required=True)
    parser.add_argument("--candidate", required=True, type=Path)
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

    query = urllib.parse.urlencode({"limit": "20"})
    recent = request("GET", f"/channels/{args.channel_id}/messages?{query}", bearer)
    if isinstance(recent, list):
        for message in recent:
            if not isinstance(message, dict) or str(message.get("author", {}).get("id")) != bot_id:
                continue
            embeds = message.get("embeds") or []
            if embeds and matches(embed, embeds[0]):
                message_id = str(message.get("id"))
                print(json.dumps({
                    "status": "ALREADY_PRESENT",
                    "guild_id": args.guild_id,
                    "channel_id": args.channel_id,
                    "message_id": message_id,
                    "candidate_sha256": digest,
                    "message_url": f"https://discord.com/channels/{args.guild_id}/{args.channel_id}/{message_id}",
                }, separators=(",", ":")))
                return

    posted = request("POST", f"/channels/{args.channel_id}/messages", bearer, {
        "content": "",
        "embeds": [embed],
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
        or not matches(embed, embeds[0])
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
