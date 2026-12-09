#!/usr/bin/env python3
"""Portable, token-safe Discord REST effector (send/edit/pin/read/create-channel).

Sibling of scripts/discord_management.py, which is Linux-path bound (reads
~/.hermes/.env and fails closed on a group/world-readable secret store). This
one resolves the active profile's env file on either platform, reads
DISCORD_BOT_TOKEN by NAME only, and never prints, hashes, or persists it.

Examples:
  python discord_rest_effector.py me
  python discord_rest_effector.py channels --guild-id <guild>
  python discord_rest_effector.py create-channel --guild-id <g> --parent-id <cat> --name "📥┃slug" --topic "..."
  python discord_rest_effector.py send-embed --channel-id <ch> --candidate /abs/embed.json
  python discord_rest_effector.py pin --channel-id <ch> --message-id <id>
  python discord_rest_effector.py read-message --channel-id <ch> --message-id <id>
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
UA = "Venix-Hermes-Discord-Effector/1.0"


def stop(msg: str):
    raise SystemExit(f"BLOCKED: {msg}")


def env_candidates() -> list[Path]:
    explicit = os.environ.get("HERMES_ENV_FILE")
    out = [Path(explicit)] if explicit else []
    local = os.environ.get("LOCALAPPDATA")
    if local:  # Windows: profile env lives beside the profile, not in ~/.hermes
        out.append(Path(local) / "hermes" / "profiles" / "venix" / ".env")
    out.append(Path.home() / ".hermes" / "profiles" / "venix" / ".env")
    out.append(Path.home() / ".hermes" / ".env")
    return out


def token() -> str:
    for path in env_candidates():
        try:
            if os.name != "nt" and stat.S_IMODE(path.stat().st_mode) & 0o077:
                stop(f"secret store permissions are too broad: {path}")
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


def request(method: str, route: str, body=None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": f"Bot {token()}", "Accept": "application/json", "User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{route}", data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as resp:
            raw = resp.read(5_000_000)
            return resp.status, (json.loads(raw.decode("utf-8")) if raw else {})
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:800]
        raise SystemExit(f"DISCORD_HTTP_ERROR status={exc.code} route={route} detail={detail}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise SystemExit(f"DISCORD_NETWORK_OR_RESPONSE_ERROR route={route}") from None


def me():
    _, who = request("GET", "/users/@me")
    if not who.get("bot"):
        stop("authenticated principal is not a bot")
    print(json.dumps({"id": who["id"], "username": who["username"], "bot": True}, separators=(",", ":")))
    return who


def channels(guild_id: str):
    _, chans = request("GET", f"/guilds/{guild_id}/channels")
    out = [{"id": c["id"], "name": c["name"], "type": c["type"],
            "parent_id": c.get("parent_id"), "position": c.get("position")} for c in chans]
    print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))


def create_channel(args):
    me()
    _, chans = request("GET", f"/guilds/{args.guild_id}/channels")
    for c in chans:
        if c["name"] == args.name:
            print(json.dumps({"status": "ALREADY_EXISTS", "id": c["id"], "name": c["name"],
                              "parent_id": c.get("parent_id")}, ensure_ascii=False, separators=(",", ":")))
            return
    _, made = request("POST", f"/guilds/{args.guild_id}/channels",
                      {"name": args.name, "type": 0, "parent_id": args.parent_id, "topic": args.topic})
    _, back = request("GET", f"/channels/{made['id']}")
    ok = (back["name"] == args.name and str(back.get("parent_id")) == args.parent_id
          and back["type"] == 0 and (back.get("topic") or "") == args.topic)
    print(json.dumps({"status": "CREATED_AND_VERIFIED" if ok else "CREATED_VERIFY_MISMATCH",
                      "id": back["id"], "name": back["name"], "type": back["type"],
                      "parent_id": back.get("parent_id"), "position": back.get("position"),
                      "topic": back.get("topic")}, ensure_ascii=False, separators=(",", ":")))
    if not ok:
        sys.exit(2)


def load_embed(path: str):
    raw = Path(path).read_bytes()
    emb = json.loads(raw.decode("utf-8"))
    if not isinstance(emb, dict) or "embeds" in emb or "channel_id" in emb:
        stop("candidate must be a bare Discord embed object")
    title, desc, fields = emb.get("title", ""), emb.get("description", ""), emb.get("fields") or []
    if not isinstance(title, str) or not isinstance(desc, str) or not isinstance(fields, list):
        stop("candidate text or fields invalid")
    total = len(title) + len(desc) + len((emb.get("footer") or {}).get("text", ""))
    if len(title) > 256 or len(desc) > 4096 or len(fields) > 25:
        stop("candidate exceeds Discord title/description/field-count bounds")
    for f in fields:
        if not isinstance(f, dict):
            stop("field must be an object")
        if len(f.get("name", "")) > 256 or len(f.get("value", "")) > 1024:
            stop("field exceeds Discord bounds")
        total += len(f.get("name", "")) + len(f.get("value", ""))
    if total > 6000:
        stop("candidate exceeds total embed text bound")
    return emb, hashlib.sha256(raw).hexdigest(), total


def fields_match(exp, act) -> bool:
    exp, act = exp or [], act or []
    if len(exp) != len(act):
        return False
    for a, b in zip(exp, act):
        for k, v in a.items():
            if k == "inline" and k not in b:  # Discord adds inline:false on read-back
                continue
            if b.get(k) != v:
                return False
    return True


def embed_match(exp, act) -> bool:
    if not isinstance(act, dict):
        return False
    for k, v in exp.items():
        if k == "fields":
            if not fields_match(v, act.get("fields")):
                return False
        elif act.get(k) != v:
            return False
    return True


def send_embed(args):
    emb, digest, total = load_embed(args.candidate)
    who = me()
    _, recent = request("GET", f"/channels/{args.channel_id}/messages?limit=50")
    if isinstance(recent, list):
        for m in recent:
            if (str((m.get("author") or {}).get("id")) == who["id"]
                    and (m.get("embeds") or []) and embed_match(emb, m["embeds"][0])):
                print(json.dumps({"status": "ALREADY_PRESENT", "message_id": m["id"],
                                  "candidate_sha256": digest}, separators=(",", ":")))
                return
    _, posted = request("POST", f"/channels/{args.channel_id}/messages",
                        {"content": "", "embeds": [emb], "allowed_mentions": {"parse": []}})
    mid = posted.get("id")
    if not isinstance(mid, str):
        stop("POST returned no message id")
    _, back = request("GET", f"/channels/{args.channel_id}/messages/{mid}")
    if (str(back.get("channel_id")) != args.channel_id
            or str((back.get("author") or {}).get("id")) != who["id"] or not (back.get("embeds") or [])):
        stop("read-back identity or embed missing")
    if not embed_match(emb, back["embeds"][0]):
        stop("read-back embed mismatch")
    print(json.dumps({"status": "SENT_AND_VERIFIED", "message_id": mid, "candidate_sha256": digest,
                      "title": emb.get("title"), "total_chars": total,
                      "field_names": [f.get("name") for f in (back["embeds"][0].get("fields") or [])]},
                     ensure_ascii=False, separators=(",", ":")))


def pin(args):
    who = me()
    _, msg = request("GET", f"/channels/{args.channel_id}/messages/{args.message_id}")
    if str((msg.get("author") or {}).get("id")) != who["id"]:
        stop("target message is not owned by the authenticated bot")
    request("PUT", f"/channels/{args.channel_id}/pins/{args.message_id}")
    _, pins = request("GET", f"/channels/{args.channel_id}/pins")
    ids = {str(m["id"]) for m in pins} if isinstance(pins, list) else set()
    ok = args.message_id in ids
    print(json.dumps({"status": "PINNED_AND_VERIFIED" if ok else "PIN_STATE_MISMATCH",
                      "message_id": args.message_id, "pin_count": len(ids)}, separators=(",", ":")))
    if not ok:
        sys.exit(3)


def read_message(args):
    _, msg = request("GET", f"/channels/{args.channel_id}/messages/{args.message_id}")
    embeds = msg.get("embeds") or []
    print(json.dumps({"id": msg["id"], "channel_id": msg["channel_id"], "pinned": msg.get("pinned"),
                      "author": (msg.get("author") or {}).get("username"),
                      "mention_everyone": bool(msg.get("mention_everyone")),
                      "content": msg.get("content"),
                      "embed_titles": [e.get("title") for e in embeds],
                      "field_names": [[f.get("name") for f in (e.get("fields") or [])] for e in embeds]},
                     ensure_ascii=False, separators=(",", ":")))


def _norm(text: str) -> str:
    """Normalize a message body for comparison: strip terminal CRLF only."""
    return (text or "").replace("\r\n", "\n").rstrip("\n")


def send_text(args):
    """Send one plain markdown message; the owner must explicitly ask for a ping."""
    raw = Path(args.content_file).read_bytes()
    content = _norm(raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    if not content:
        stop("content file is empty")
    if len(content) > 2000:
        stop(f"content exceeds Discord's 2000-character limit: {len(content)}")
    parse = ["everyone"] if args.mention_everyone else []
    if not parse and "@everyone" in content:
        stop("content contains @everyone but --mention-everyone was not passed")
    if parse and "@everyone" not in content:
        stop("--mention-everyone passed but body has no @everyone token (allowed_mentions only authorizes; it does not mention)")
    who = me()
    _, recent = request("GET", f"/channels/{args.channel_id}/messages?limit=50")
    if isinstance(recent, list):
        for m in recent:
            if (str((m.get("author") or {}).get("id")) == who["id"]
                    and _norm(m.get("content") or "") == content):
                print(json.dumps({"status": "ALREADY_PRESENT", "message_id": m["id"],
                                  "candidate_sha256": digest}, separators=(",", ":")))
                return
    _, posted = request("POST", f"/channels/{args.channel_id}/messages",
                        {"content": content, "allowed_mentions": {"parse": parse}})
    mid = posted.get("id")
    if not isinstance(mid, str):
        stop("POST returned no message id")
    _, back = request("GET", f"/channels/{args.channel_id}/messages/{mid}")
    if str(back.get("channel_id")) != args.channel_id or str((back.get("author") or {}).get("id")) != who["id"]:
        stop("read-back identity mismatch")
    if _norm(back.get("content") or "") != content:
        stop("read-back content mismatch")
    if bool(back.get("mention_everyone")) != bool(args.mention_everyone):
        stop(f"read-back mention_everyone={back.get('mention_everyone')} expected={args.mention_everyone}")
    print(json.dumps({"status": "SENT_AND_VERIFIED", "message_id": mid, "candidate_sha256": digest,
                      "chars": len(content), "mention_everyone": bool(back.get("mention_everyone")),
                      "channel_id": back["channel_id"], "author": (back.get("author") or {}).get("username")},
                     ensure_ascii=False, separators=(",", ":")))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("me").set_defaults(func=lambda a: me())
    c = sub.add_parser("channels"); c.add_argument("--guild-id", required=True)
    c.set_defaults(func=lambda a: channels(a.guild_id))
    cc = sub.add_parser("create-channel")
    for flag in ("--guild-id", "--parent-id", "--name", "--topic"):
        cc.add_argument(flag, required=True)
    cc.set_defaults(func=create_channel)
    se = sub.add_parser("send-embed")
    se.add_argument("--channel-id", required=True); se.add_argument("--candidate", required=True)
    se.set_defaults(func=send_embed)
    st = sub.add_parser("send-text")
    st.add_argument("--channel-id", required=True); st.add_argument("--content-file", required=True)
    st.add_argument("--mention-everyone", action="store_true",
                    help="owner-requested @everyone ping; omit for a no-ping post")
    st.set_defaults(func=send_text)
    pi = sub.add_parser("pin")
    pi.add_argument("--channel-id", required=True); pi.add_argument("--message-id", required=True)
    pi.set_defaults(func=pin)
    rm = sub.add_parser("read-message")
    rm.add_argument("--channel-id", required=True); rm.add_argument("--message-id", required=True)
    rm.set_defaults(func=read_message)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
