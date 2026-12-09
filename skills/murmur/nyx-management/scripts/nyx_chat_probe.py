#!/usr/bin/env python3
"""Probe Nyx's OWN /chat through the control plane, HMAC-signed.

WHY THIS EXISTS. Deployment gates require "a real text support reply" and a
probe of the deployed behaviour. Reading the DB, the journal, or `systemctl
is-active` proves the process; it does not prove what the bot now answers. This
runs one real turn through the live pipeline and prints the reason, the tools it
chose, and the reply.

WHAT IT DOES NOT PROVE. The control plane runs the agent pipeline and returns
the reply; it does NOT post to Discord. A transport-level change (an embed, a
message shape, splitting) is therefore UNVERIFIED by this script — say so
rather than implying you watched it land in a channel. For transport, read the
service log for the delivery path or post a real message.

USAGE (on the host that runs the control plane):
    python3 nyx_chat_probe.py 'How many CPU cores does the Linggango server have?'
    python3 nyx_chat_probe.py --root /opt/nyx 'is 8GB enough?'

Signing contract, read off the verifier rather than guessed:
    canonical = METHOD \\n PATH \\n sha256_hex(raw_body) \\n timestamp_ms
    X-Nyx-Signature / X-Nyx-Timestamp headers, HMAC-SHA256, hex digest.

TWO TRAPS THAT COST ROUND TRIPS, both measured:
  * The timestamp is MILLISECONDS. Seconds signs correctly and is rejected as
    outside the replay window, which reads as `unauthorized` and looks like a
    wrong key rather than a wrong unit.
  * The body field is `message`, not `text`. The signature validates first, so a
    wrong field name returns `message_required` from a request that
    authenticated fine.
"""

import hashlib
import hmac
import json
import os
import sys
import time
import urllib.request

DEFAULT_HOST = "http://127.0.0.1:3198"
ENV_FILE = "etc/nyx-control.env"  # relative to --root


def control_key(root: str) -> str:
    for path in (os.path.join(root, ENV_FILE), "/etc/nyx-control.env"):
        try:
            fh = open(path)
        except OSError:
            continue
        with fh:
            for line in fh:
                line = line.strip()
                if line.startswith("NYX_CONTROL_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("NYX_CONTROL_KEY not found — pass --root /opt/nyx")


def ask(key: str, text: str, base: str = DEFAULT_HOST, surface: str = "probe") -> dict:
    body = json.dumps({"message": text, "surface": surface})
    path = "/chat"
    # MILLISECONDS. Seconds is rejected as a stale replay.
    ts = str(int(time.time() * 1000))
    digest = hashlib.sha256(body.encode()).hexdigest()
    canonical = "\n".join(["POST", path, digest, ts])
    sig = hmac.new(key.encode(), canonical.encode(), hashlib.sha256).hexdigest()

    req = urllib.request.Request(
        base + path,
        data=body.encode(),
        method="POST",
        headers={
            "content-type": "application/json",
            "X-Nyx-Signature": sig,
            "X-Nyx-Timestamp": ts,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode())
    except Exception as exc:  # noqa: BLE001
        # A refusal here is the probe's own bug far more often than the bot's —
        # check the two traps above before reporting a service problem.
        return {"probe_error": str(exc)}


def main(argv: list[str]) -> int:
    root = "/opt/nyx"
    args = list(argv[1:])
    if "--root" in args:
        i = args.index("--root")
        root = args[i + 1]
        del args[i : i + 2]
    if not args:
        print(__doc__)
        return 2

    key = control_key(root)
    for question in args:
        out = ask(key, question)
        print(f"=== {question}")
        print("  reason:", out.get("reason", out.get("error", out.get("probe_error"))))
        print("  tools :", out.get("tools"))
        reply = (out.get("reply") or "").replace("\n", " ")
        print("  reply :", reply[:400])
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
