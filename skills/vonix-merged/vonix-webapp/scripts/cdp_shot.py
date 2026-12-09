#!/usr/bin/env python3
"""Screenshot a URL with a real session cookie, over raw CDP.

Why this exists: `chrome --headless --screenshot` has no way to send a cookie, so
any auth-dependent page renders its signed-out state. Testing a "signed in" page
that way always passes and proves nothing.

Speaks the devtools websocket by hand (base64 handshake, masked client frames) so
there is no third-party dependency.

Usage:
    python3 cdp_shot.py <url> <cookie-name> <cookie-value> <out.png> [profile-dir]

Exits non-zero if the cookie could not be set or the page could not be captured —
a screenshot of the wrong state is worse than no screenshot.
"""
import base64
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

CDP_PORT = 9334


class WS:
    """Minimal websocket client: enough for CDP's request/response frames."""

    def __init__(self, url):
        rest = url.split("://", 1)[1]
        hostport, path = rest.split("/", 1)
        host, port = hostport.split(":")
        self.s = socket.create_connection((host, int(port)), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            "GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\n"
            "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n" % (path, hostport, key)
        )
        self.s.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.s.recv(4096)
        if b"101" not in buf.split(b"\r\n")[0]:
            raise SystemExit("websocket upgrade failed: %r" % buf[:120])

    def send(self, obj):
        payload = json.dumps(obj).encode()
        hdr = bytearray([0x81])
        n = len(payload)
        mask = os.urandom(4)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack(">H", n)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack(">Q", n)
        hdr += mask
        self.s.sendall(bytes(hdr) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.s.recv(n - len(buf))
            if not chunk:
                raise EOFError
            buf += chunk
        return buf

    def recv(self):
        _b1, b2 = self._recv_exact(2)
        ln = b2 & 0x7F
        if ln == 126:
            ln = struct.unpack(">H", self._recv_exact(2))[0]
        elif ln == 127:
            ln = struct.unpack(">Q", self._recv_exact(8))[0]
        return json.loads(self._recv_exact(ln))

    def call(self, method, params=None, mid=None):
        self.send({"id": mid, "method": method, "params": params or {}})
        while True:
            msg = self.recv()
            if msg.get("id") == mid:
                return msg


def http(path):
    with urllib.request.urlopen(
        "http://127.0.0.1:%d%s" % (CDP_PORT, path), timeout=10
    ) as r:
        return json.load(r)


def main():
    url, cookie_name, cookie_value, out = sys.argv[1:5]
    profile = sys.argv[5] if len(sys.argv) > 5 else tempfile.mkdtemp(prefix="cdp-profile-")

    chrome = subprocess.Popen(
        [
            "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
            "--password-store=basic",
            "--remote-debugging-port=%d" % CDP_PORT,
            "--user-data-dir=%s" % profile,
            "--window-size=1000,1500", "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        target = None
        for _ in range(50):
            time.sleep(0.4)
            try:
                tabs = http("/json/list")
                target = next((t for t in tabs if t.get("type") == "page"), None)
                if target:
                    break
            except Exception:
                continue
        if not target:
            raise SystemExit("no CDP page target")

        ws = WS(target["webSocketDebuggerUrl"])
        ws.call("Network.enable", mid=1)
        res = ws.call(
            "Network.setCookie",
            {
                "name": cookie_name, "value": cookie_value,
                "domain": "127.0.0.1", "path": "/",
                "httpOnly": True, "secure": False,
            },
            mid=2,
        )
        if not res.get("result", {}).get("success"):
            raise SystemExit("setCookie was refused: %r" % res)

        ws.call("Page.enable", mid=3)
        ws.call("Page.navigate", {"url": url}, mid=4)
        time.sleep(7)  # let the page's fetches settle
        shot = ws.call(
            "Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True}, mid=5
        )
        with open(out, "wb") as fh:
            fh.write(base64.b64decode(shot["result"]["data"]))
        print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=8)
        except Exception:
            chrome.kill()


if __name__ == "__main__":
    main()
