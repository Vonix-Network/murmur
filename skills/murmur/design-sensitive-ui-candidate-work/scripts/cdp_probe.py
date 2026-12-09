#!/usr/bin/env python3
"""Dependency-free Chrome DevTools Protocol probe.

Exists because a CDP client is the only reliable way to read computed style and
layout geometry out of a real render, and shelling out to a browser binary with
`--screenshot` alone cannot tell you why the page looks wrong. Standard library
only: raw WebSocket framing over a socket, no third-party packages.

Usage
-----
Start a headless browser with a fixed debugging port:

    google-chrome --headless=new --disable-gpu --no-sandbox \
        --remote-debugging-port=9333 --window-size=1440,900 about:blank

Then, from Python:

    from cdp_probe import CDP
    c = CDP("http://127.0.0.1:8899/")
    c.call("Page.enable"); c.call("Runtime.enable")
    c.call("Page.navigate", url="http://127.0.0.1:8899/")
    c.call("Emulation.setDeviceMetricsOverride", width=390, height=844,
           deviceScaleFactor=1, mobile=True)
    print(c.call("Runtime.evaluate",
                 expression="document.title", returnByValue=True))
    c.close()

Set the device metrics BEFORE navigating so responsive rules evaluate at the
target width on first paint.
"""

import base64
import json
import os
import socket
import struct
import time
import urllib.parse
import urllib.request


class WS:
    """Minimal RFC6455 client: enough for CDP request/response traffic."""

    def __init__(self, url, timeout=25):
        u = urllib.parse.urlparse(url)
        self.s = socket.create_connection((u.hostname, u.port or 80), timeout)
        self.s.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        path = u.path + (("?" + u.query) if u.query else "")
        req = (
            f"GET {path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\n"
            f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.s.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise ConnectionError("handshake closed early")
            buf += chunk
        if b"101" not in buf.split(b"\r\n")[0]:
            raise ConnectionError(buf[:200])

    def send(self, obj):
        data = json.dumps(obj).encode()
        header = bytearray([0x81])
        n = len(data)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        mask = os.urandom(4)
        header += mask
        self.s.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _read(self, n):
        out = b""
        while len(out) < n:
            chunk = self.s.recv(n - len(out))
            if not chunk:
                raise EOFError
            out += chunk
        return out

    def recv(self):
        _, b1 = self._read(2)
        ln = b1 & 0x7F
        if ln == 126:
            ln = struct.unpack(">H", self._read(2))[0]
        elif ln == 127:
            ln = struct.unpack(">Q", self._read(8))[0]
        return json.loads(self._read(ln).decode())


class CDP:
    """One page target. `call` returns the raw CDP response dict."""

    def __init__(self, url="about:blank", ws_port=9333):
        req = urllib.request.Request(
            f"http://127.0.0.1:{ws_port}/json/new"
            + "?"
            + urllib.parse.quote(url, safe=""),
            method="PUT",
        )
        target = json.load(urllib.request.urlopen(req))
        self.ws = WS(target["webSocketDebuggerUrl"])
        self.id = 0

    def call(self, method, **params):
        self.id += 1
        self.ws.send({"id": self.id, "method": method, "params": params})
        while True:
            msg = self.ws.recv()
            if msg.get("id") == self.id:
                return msg

    def value(self, expression, await_promise=True):
        """Evaluate `expression` and return the JS value (or an ERROR dict)."""
        r = self.call(
            "Runtime.evaluate",
            expression=expression,
            returnByValue=True,
            awaitPromise=await_promise,
        )
        result = r.get("result", {})
        if "exceptionDetails" in result:
            return {"ERROR": result["exceptionDetails"].get("text")}
        return result.get("result", {}).get("value")

    def close(self):
        try:
            self.ws.s.close()
        except Exception:
            pass


GEOMETRY_JS = r"""
(() => {
  const box = el => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y),
            w: Math.round(r.width), h: Math.round(r.height),
            right: Math.round(r.right), bottom: Math.round(r.bottom)};
  };
  const overlaps = (a, b) => !!(a && b && a.x < b.right && a.right > b.x
                              && a.y < b.bottom && a.bottom > b.y);
  const q = s => document.querySelector(s);
  const named = {};
  document.querySelectorAll('[data-probe]').forEach(el => {
    named[el.getAttribute('data-probe')] = box(el);
  });
  return {
    viewport: {w: innerWidth, h: innerHeight},
    overflowX: document.documentElement.scrollWidth > innerWidth,
    overflowY: document.documentElement.scrollHeight > innerHeight,
    scrollW: document.documentElement.scrollWidth,
    cssSheets: document.styleSheets.length,
    boxes: named,
    collisions: (() => {
      const ks = Object.keys(named);
      const out = {};
      for (let i = 0; i < ks.length; i++)
        for (let j = i + 1; j < ks.length; j++)
          if (overlaps(named[ks[i]], named[ks[j]]))
            out[ks[i] + '_vs_' + ks[j]] = true;
      return out;
    })()
  };
})()
"""


def probe(url, width, height, wait=4.0, js=GEOMETRY_JS, ws_port=9333):
    """Navigate at a fixed viewport and return one evaluated payload."""
    c = CDP(url, ws_port=ws_port)
    c.call("Page.enable")
    c.call("Runtime.enable")
    c.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
           deviceScaleFactor=1, mobile=width < 700)
    c.call("Page.navigate", url=url)
    time.sleep(wait)
    out = c.value(js)
    c.close()
    return out


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8899/"
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 900
    print(json.dumps(probe(target, w, h), indent=2))
