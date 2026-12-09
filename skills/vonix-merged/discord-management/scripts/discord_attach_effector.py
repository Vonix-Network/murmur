#!/usr/bin/env python3
"""Attachment-capable Discord REST effector (Windows venix profile and Linux).

Why this exists: `discord_management.py` and `discord_rest_effector.py` cover
text / embed / pin / read, but neither can upload a file. A release post usually
needs the artifact attached, so this sibling adds multipart `send-file`, `delete`,
and `verify-file`, plus the transport rules that otherwise cost a debug cycle.

Rules baked in (each one learned the hard way):
  * the token is read from the profile .env BY NAME and never printed;
  * every request sends a User-Agent - Cloudflare fronts discord.com and answers
    bare urllib with `HTTP 403 {"message": "error code: 1010"}`, even on
    `GET /users/@me` with a perfectly valid bot token;
  * `DELETE` answers 204 with an EMPTY body, so code that always calls
    `json.loads(response)` raises on success - empty body == success, then a
    follow-up GET must 404 (`code 10008`) and that 404 is the delete proof;
  * `send-text` posts the file's bytes verbatim. Never hand it a payload JSON or
    the channel receives literal `{"content": ...}`. Keep the embed envelope in
    `.json` for send-file and the body alone in `.txt` for send-text;
  * attachments are proven by re-hashing the CDN copy (`verify-file`), never by
    size equality or by the POST receipt.

Usage
-----
  python discord_attach_effector.py me
  python discord_attach_effector.py read        --channel-id ID [--limit N]
  python discord_attach_effector.py send-text   --channel-id ID --content-file BODY.txt
  python discord_attach_effector.py send-file   --channel-id ID --payload-file PAYLOAD.json --file ARTIFACT
  python discord_attach_effector.py verify-file --channel-id ID --message-id MID [--expect-sha256 HEX]
  python discord_attach_effector.py delete      --channel-id ID --message-id MID

Token lookup: $DISCORD_ENV_FILE, else %LOCALAPPDATA%/hermes/profiles/venix/.env,
else ~/.hermes/.env.
"""
import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
import uuid

API = "https://discord.com/api/v10"
UA = "DiscordBot (https://vonix.network, 1.0)"
BROWSER_UA = "Mozilla/5.0 (compatible; vonix-release-check/1.0)"


def env_path():
    explicit = os.environ.get("DISCORD_ENV_FILE")
    if explicit:
        return explicit
    win = os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", "profiles", "venix", ".env")
    if os.path.exists(win):
        return win
    return os.path.join(os.path.expanduser("~"), ".hermes", ".env")


def token():
    path = env_path()
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("DISCORD_BOT_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("DISCORD_BOT_TOKEN not found in " + path)


def call(method, path, tok, body=None, ctype="application/json", raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bot " + tok)
    req.add_header("User-Agent", UA)
    if data is not None:
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", "replace")
            return json.loads(text) if text.strip() else {"ok": True, "status": resp.status}
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode("utf-8", "replace")
        raise SystemExit("HTTP %s %s -> %s" % (exc.code, path, payload[:800]))


def multipart(fields, files):
    boundary = "----vonix" + uuid.uuid4().hex
    out = b""
    for name, value in fields.items():
        out += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                % (boundary, name, value)).encode()
    for name, fpath in files.items():
        with open(fpath, "rb") as fh:
            blob = fh.read()
        out += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                "Content-Type: application/octet-stream\r\n\r\n"
                % (boundary, name, os.path.basename(fpath))).encode()
        out += blob + b"\r\n"
    out += ("--%s--\r\n" % boundary).encode()
    return out, "multipart/form-data; boundary=" + boundary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--channel-id")
    ap.add_argument("--message-id")
    ap.add_argument("--content-file")
    ap.add_argument("--payload-file")
    ap.add_argument("--file")
    ap.add_argument("--expect-sha256")
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()
    tok = token()

    if args.cmd == "me":
        me = call("GET", "/users/@me", tok)
        print(json.dumps({"id": me["id"], "username": me["username"], "bot": me.get("bot")}))

    elif args.cmd == "read":
        msgs = call("GET", "/channels/%s/messages?limit=%d" % (args.channel_id, args.limit), tok)
        for msg in reversed(msgs):
            embeds = msg.get("embeds") or []
            print(json.dumps({
                "id": msg["id"],
                "author": msg["author"]["username"],
                "embeds": len(embeds),
                "embed_titles": [e.get("title") for e in embeds],
                "files": [a.get("filename") for a in (msg.get("attachments") or [])],
                "content": (msg.get("content") or "")[:300],
                "mention_everyone": msg.get("mention_everyone"),
            }, ensure_ascii=False))

    elif args.cmd == "send-text":
        body = open(args.content_file, encoding="utf-8").read()
        if body.lstrip().startswith("{"):
            raise SystemExit("refusing: content file looks like a payload JSON; pass the body text only")
        sent = call("POST", "/channels/%s/messages" % args.channel_id, tok,
                    {"content": body, "allowed_mentions": {"parse": []}})
        back = call("GET", "/channels/%s/messages/%s" % (args.channel_id, sent["id"]), tok)
        print(json.dumps({"id": back["id"], "author": back["author"]["username"],
                          "body_matches": back.get("content") == body,
                          "mention_everyone": back.get("mention_everyone")}))

    elif args.cmd == "send-file":
        payload = open(args.payload_file, encoding="utf-8").read()
        raw, ctype = multipart({"payload_json": payload}, {"files[0]": args.file})
        sent = call("POST", "/channels/%s/messages" % args.channel_id, tok, raw=raw, ctype=ctype)
        back = call("GET", "/channels/%s/messages/%s" % (args.channel_id, sent["id"]), tok)
        print(json.dumps({
            "id": back["id"], "author": back["author"]["username"],
            "embeds": len(back.get("embeds") or []),
            "attachments": [{"filename": a["filename"], "size": a["size"], "url": a["url"]}
                            for a in (back.get("attachments") or [])],
        }))

    elif args.cmd == "verify-file":
        msg = call("GET", "/channels/%s/messages/%s" % (args.channel_id, args.message_id), tok)
        atts = msg.get("attachments") or []
        if not atts:
            raise SystemExit("no attachment on that message")
        att = atts[0]
        req = urllib.request.Request(att["url"], headers={"User-Agent": BROWSER_UA})
        with urllib.request.urlopen(req, timeout=120) as resp:
            blob = resp.read()
        digest = hashlib.sha256(blob).hexdigest()
        ok = (args.expect_sha256 is None) or (digest.lower() == args.expect_sha256.lower())
        print(json.dumps({"message_id": msg["id"], "filename": att["filename"],
                          "declared_size": att["size"], "downloaded_size": len(blob),
                          "sha256": digest, "expected": args.expect_sha256, "match": ok}))
        if not ok:
            raise SystemExit("attachment digest mismatch")

    elif args.cmd == "delete":
        call("DELETE", "/channels/%s/messages/%s" % (args.channel_id, args.message_id), tok)
        try:
            call("GET", "/channels/%s/messages/%s" % (args.channel_id, args.message_id), tok)
            print(json.dumps({"deleted": False, "note": "message still readable"}))
        except SystemExit as exc:
            print(json.dumps({"deleted": "404" in str(exc), "id": args.message_id,
                              "readback": "404 confirmed"}))

    else:
        raise SystemExit("unknown cmd: " + args.cmd)


if __name__ == "__main__":
    main()
