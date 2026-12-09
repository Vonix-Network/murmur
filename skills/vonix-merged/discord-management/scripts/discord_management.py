#!/usr/bin/env python3
"""Token-safe Discord management for bounded sends, edits, reads, and pins."""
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
USER_AGENT = "Venix-Hermes-Discord-Management/1.0"


def stop(message: str) -> None:
    raise SystemExit(f"BLOCKED: {message}")


def token() -> str:
    env_path = Path.home() / ".hermes" / ".env"
    try:
        mode = stat.S_IMODE(env_path.stat().st_mode)
        if mode & 0o077:
            stop("secret store permissions are too broad")
        lines = env_path.read_text(encoding="utf-8").splitlines()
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


def request(method: str, route: str, bearer: str, body: dict | None = None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": f"Bot {bearer}", "Accept": "application/json", "User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{route}", data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as response:
            raw = response.read(1_100_000)
            return response.status, json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise SystemExit(f"DISCORD_HTTP_ERROR status={exc.code} route={route} detail={detail}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise SystemExit(f"DISCORD_NETWORK_OR_RESPONSE_ERROR route={route}") from None


def load_embed(path: Path) -> tuple[dict, str, dict]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        stop("candidate unreadable")
    if not isinstance(value, dict) or "embeds" in value or "channel_id" in value:
        stop("candidate must be a bare Discord embed object")
    title = value.get("title", "")
    description = value.get("description", "")
    fields = value.get("fields") or []
    footer = value.get("footer") or {}
    if not isinstance(title, str) or not isinstance(description, str) or not isinstance(fields, list):
        stop("candidate text or fields invalid")
    if len(title) > 256 or len(description) > 4096 or len(fields) > 25:
        stop("candidate exceeds Discord title/description/field bounds")
    if not isinstance(footer, dict) or not isinstance(footer.get("text", ""), str) or len(footer.get("text", "")) > 2048:
        stop("candidate footer invalid or over bound")
    total = len(title) + len(description) + len(footer.get("text", ""))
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
    receipt = {"raw_sha256": hashlib.sha256(raw).hexdigest(), "canonical_sha256": hashlib.sha256(canonical).hexdigest(), "fields": len(fields), "total_chars": total, "limit": 6000}
    return value, receipt["raw_sha256"], receipt


def fields_match(expected, actual) -> bool:
    expected, actual = expected or [], actual or []
    if len(expected) != len(actual):
        return False
    for left, right in zip(expected, actual):
        for key, value in left.items():
            if key == "inline" and key not in right:
                continue
            if right.get(key) != value:
                return False
    return True


def embed_match(expected: dict, actual: dict) -> bool:
    if not isinstance(actual, dict):
        return False
    for key, value in expected.items():
        if key == "fields":
            if not fields_match(value, actual.get("fields")):
                return False
        elif actual.get(key) != value:
            return False
    return True


def identity(guild_id: str, channel_id: str):
    bearer = token()
    status, channel = request("GET", f"/channels/{channel_id}", bearer)
    if status != 200 or not isinstance(channel, dict) or str(channel.get("id")) != channel_id:
        stop("target channel identity mismatch")
    if str(channel.get("guild_id")) != guild_id:
        stop("target channel guild mismatch")
    _, me = request("GET", "/users/@me", bearer)
    if not isinstance(me, dict) or not me.get("bot") or not isinstance(me.get("id"), str):
        stop("authenticated principal is not a bot")
    return bearer, me, channel


def read_message(channel_id: str, message_id: str, bearer: str):
    status, message = request("GET", f"/channels/{channel_id}/messages/{message_id}", bearer)
    if status != 200 or not isinstance(message, dict):
        stop("message read-back unavailable")
    return message


def require_bot_message(message: dict, channel_id: str, bot_id: str) -> None:
    if str(message.get("channel_id")) != channel_id:
        stop("message channel mismatch")
    author = message.get("author") or {}
    if str(author.get("id")) != bot_id or not author.get("bot"):
        stop("target message is not owned by the authenticated bot")


def verify_embed_readback(message: dict, channel_id: str, message_id: str, bot_id: str, candidate: dict) -> None:
    require_bot_message(message, channel_id, bot_id)
    if str(message.get("id")) != message_id or not (message.get("embeds") or []):
        stop("exact message read-back missing embed or ID")
    if not embed_match(candidate, message["embeds"][0]):
        stop("exact embed read-back mismatch")


def validate_command(args) -> None:
    _, _, receipt = load_embed(Path(args.candidate))
    print(json.dumps({"status": "VALID", "candidate": args.candidate, **receipt}, separators=(",", ":")))


def send_embed(args) -> None:
    candidate, digest, receipt = load_embed(Path(args.candidate))
    bearer, me, _ = identity(args.guild_id, args.channel_id)
    bot_id = me["id"]
    query = urllib.parse.urlencode({"limit": "20"})
    _, recent = request("GET", f"/channels/{args.channel_id}/messages?{query}", bearer)
    if isinstance(recent, list):
        for message in recent:
            if str((message.get("author") or {}).get("id")) == bot_id and (message.get("embeds") or []) and embed_match(candidate, message["embeds"][0]):
                message_id = str(message.get("id"))
                print(json.dumps({"status": "ALREADY_PRESENT", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": message_id, "candidate_sha256": digest, "bounds": receipt}, separators=(",", ":")))
                return
    _, posted = request("POST", f"/channels/{args.channel_id}/messages", bearer, {"content": "", "embeds": [candidate], "allowed_mentions": {"parse": []}})
    message_id = posted.get("id") if isinstance(posted, dict) else None
    if not isinstance(message_id, str):
        stop("POST returned no message ID")
    readback = read_message(args.channel_id, message_id, bearer)
    verify_embed_readback(readback, args.channel_id, message_id, bot_id, candidate)
    print(json.dumps({"status": "SENT_AND_VERIFIED", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": message_id, "candidate_sha256": digest, "bounds": receipt}, separators=(",", ":")))


def edit_embed(args) -> None:
    candidate, digest, receipt = load_embed(Path(args.candidate))
    bearer, me, _ = identity(args.guild_id, args.channel_id)
    bot_id = me["id"]
    previous = read_message(args.channel_id, args.message_id, bearer)
    require_bot_message(previous, args.channel_id, bot_id)
    if args.expected_title and (previous.get("embeds") or [{}])[0].get("title") != args.expected_title:
        stop("edit precondition title mismatch")
    if args.expected_content and args.expected_content not in (previous.get("content") or ""):
        stop("edit precondition content mismatch")
    _, patched = request("PATCH", f"/channels/{args.channel_id}/messages/{args.message_id}", bearer, {"content": "", "embeds": [candidate], "allowed_mentions": {"parse": []}})
    if str(patched.get("id")) != args.message_id:
        stop("PATCH changed message ID")
    readback = read_message(args.channel_id, args.message_id, bearer)
    verify_embed_readback(readback, args.channel_id, args.message_id, bot_id, candidate)
    print(json.dumps({"status": "EDITED_AND_VERIFIED", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": args.message_id, "candidate_sha256": digest, "bounds": receipt}, separators=(",", ":")))


def load_content(path: Path) -> str:
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        stop("content file unreadable")
    if len(content) > 2000:
        stop("message exceeds Discord content bound")
    return content


def send_text(args) -> None:
    content = load_content(Path(args.content_file))
    bearer, me, _ = identity(args.guild_id, args.channel_id)
    bot_id = me["id"]
    query = urllib.parse.urlencode({"limit": "20"})
    _, recent = request("GET", f"/channels/{args.channel_id}/messages?{query}", bearer)
    if isinstance(recent, list):
        for message in recent:
            if str((message.get("author") or {}).get("id")) == bot_id and message.get("content") == content and not (message.get("embeds") or []):
                print(json.dumps({"status": "ALREADY_PRESENT", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": str(message.get("id"))}, separators=(",", ":")))
                return
    _, posted = request("POST", f"/channels/{args.channel_id}/messages", bearer, {"content": content, "allowed_mentions": {"parse": []}})
    message_id = posted.get("id") if isinstance(posted, dict) else None
    if not isinstance(message_id, str):
        stop("POST returned no message ID")
    readback = read_message(args.channel_id, message_id, bearer)
    require_bot_message(readback, args.channel_id, bot_id)
    if str(readback.get("id")) != message_id or readback.get("content") != content:
        stop("exact text read-back mismatch")
    print(json.dumps({"status": "SENT_AND_VERIFIED", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": message_id, "content_length": len(content)}, separators=(",", ":")))


def edit_text(args) -> None:
    content = load_content(Path(args.content_file))
    bearer, me, _ = identity(args.guild_id, args.channel_id)
    previous = read_message(args.channel_id, args.message_id, bearer)
    require_bot_message(previous, args.channel_id, me["id"])
    if args.expected_content and args.expected_content not in (previous.get("content") or ""):
        stop("edit precondition content mismatch")
    _, patched = request("PATCH", f"/channels/{args.channel_id}/messages/{args.message_id}", bearer, {"content": content, "embeds": [], "allowed_mentions": {"parse": []}})
    if str(patched.get("id")) != args.message_id:
        stop("PATCH changed message ID")
    readback = read_message(args.channel_id, args.message_id, bearer)
    require_bot_message(readback, args.channel_id, me["id"])
    if str(readback.get("id")) != args.message_id or readback.get("content") != content or (readback.get("embeds") or []):
        stop("exact text edit read-back mismatch")
    print(json.dumps({"status": "EDITED_AND_VERIFIED", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": args.message_id, "content_length": len(content)}, separators=(",", ":")))


def read_command(args) -> None:
    bearer, _, _ = identity(args.guild_id, args.channel_id)
    message = read_message(args.channel_id, args.message_id, bearer)
    embeds = message.get("embeds") or []
    print(json.dumps({"status": "READ", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": message.get("id"), "author_id": (message.get("author") or {}).get("id"), "author_bot": bool((message.get("author") or {}).get("bot")), "content_length": len(message.get("content") or ""), "embed_count": len(embeds), "embed_titles": [e.get("title") for e in embeds if isinstance(e, dict)]}, separators=(",", ":")))


def pin_command(args, pinned: bool) -> None:
    bearer, me, _ = identity(args.guild_id, args.channel_id)
    message = read_message(args.channel_id, args.message_id, bearer)
    require_bot_message(message, args.channel_id, me["id"])
    method = "PUT" if pinned else "DELETE"
    request(method, f"/channels/{args.channel_id}/pins/{args.message_id}", bearer)
    _, pins = request("GET", f"/channels/{args.channel_id}/pins", bearer)
    ids = {str(m.get("id")) for m in pins if isinstance(m, dict)} if isinstance(pins, list) else set()
    actual = args.message_id in ids
    if actual != pinned:
        stop("pin state read-back mismatch")
    print(json.dumps({"status": "PINNED_AND_VERIFIED" if pinned else "UNPINNED_AND_VERIFIED", "guild_id": args.guild_id, "channel_id": args.channel_id, "message_id": args.message_id}, separators=(",", ":")))


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate-embed"); v.add_argument("--candidate", required=True); v.set_defaults(func=validate_command)
    for name, func in (("send-embed", send_embed), ("edit-embed", edit_embed), ("send-text", send_text), ("edit-text", edit_text)):
        x = sub.add_parser(name); x.add_argument("--guild-id", required=True); x.add_argument("--channel-id", required=True); x.add_argument("--content-file" if name.endswith("text") else "--candidate", required=True); x.set_defaults(func=func)
        if name == "edit-embed":
            x.add_argument("--message-id", required=True); x.add_argument("--expected-title"); x.add_argument("--expected-content")
        elif name == "edit-text":
            x.add_argument("--message-id", required=True); x.add_argument("--expected-content")
    r = sub.add_parser("read-message"); r.add_argument("--guild-id", required=True); r.add_argument("--channel-id", required=True); r.add_argument("--message-id", required=True); r.set_defaults(func=read_command)
    for name, pinned in (("pin", True), ("unpin", False)):
        x = sub.add_parser(name); x.add_argument("--guild-id", required=True); x.add_argument("--channel-id", required=True); x.add_argument("--message-id", required=True); x.set_defaults(func=lambda a, p=pinned: pin_command(a, p))
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    args.func(args)
