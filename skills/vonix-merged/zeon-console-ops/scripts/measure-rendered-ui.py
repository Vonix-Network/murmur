#!/usr/bin/env python3
"""Measure the RENDERED page over CDP — computed styles and boxes, not CSS source.

A stylesheet states intent; only the rendered box says what the operator sees.
Every layout defect this tool was written to catch (a field stretched by a flex
basis that leaked into a column, a button that would not hide because a class
out-ranks [hidden], a 3-column grid inside a 226px column) was invisible in the
CSS and obvious in the geometry.

Usage:
    measure-rendered-ui.py <file-or-url> [--hash '#providers'] [--width 1440]

Prints one line per probed element. MISSING means the selector is absent (usually
the page never mounted); NOT VISIBLE means it mounted and is genuinely hidden.
Those are different bugs.

Auth: for a live HTTPS console, pass --token-file <path> so the bearer header is
attached, and cert errors are ignored (the LAN cert may not name the bind IP).

Requires: /usr/bin/google-chrome (or chromium) and nothing else — the CDP client
below speaks raw websocket frames so there is no dependency to install.
"""

import base64
import json
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

CHROME_CANDIDATES = ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
PORT = 9333

# The selectors worth probing on the Zeon settings surfaces. Extend per task.
DEFAULT_PROBES = [
    '#ms-endpoint-form .ms-ep-grid',
    '#ms-endpoint-name', '#ms-endpoint-provider-id', '#ms-endpoint-url',
    '#ms-endpoint-api-mode', '#ms-endpoint-model', '#ms-endpoint-key',
    '#ms-endpoint-keyenv', '#ms-endpoint-use-new', '#ms-endpoint-discover',
    '#ms-endpoint-test', '#ms-endpoint-add', '#ms-endpoint-cancel',
    '#ms-set-nav', '.ms-set-nav-btn.on', '.ms-set-panels',
]


class Session:
    """Minimal CDP client over a raw websocket."""

    def __init__(self, ws_url: str):
        path = ws_url.split('://', 1)[1]
        hostport, _, rest = path.partition('/')
        host, _, port = hostport.partition(':')
        self.sock = socket.create_connection((host, int(port)), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((
            f'GET /{rest} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\n'
            f'Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n'
            f'Sec-WebSocket-Version: 13\r\n\r\n'
        ).encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            buf += self.sock.recv(4096)
        self._id = 0

    def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        msg = json.dumps({'id': self._id, 'method': method, 'params': params or {}}).encode()
        header = bytearray([0x81])
        length = len(msg)
        mask = os.urandom(4)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack('>H', length)
        else:
            header.append(0x80 | 127)
            header += struct.pack('>Q', length)
        header += mask
        self.sock.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(msg)))
        while True:
            data = json.loads(self._read_frame())
            if data.get('id') == self._id:
                return data

    def _recv_exact(self, n: int) -> bytes:
        out = b''
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise SystemExit('CDP socket closed')
            out += chunk
        return out

    def _read_frame(self) -> str:
        _b1, b2 = self._recv_exact(2)
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack('>H', self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack('>Q', self._recv_exact(8))[0]
        return self._recv_exact(length).decode('utf-8', 'replace')


def chrome_binary() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).is_file():
            return c
    raise SystemExit('no chrome/chromium found in ' + ', '.join(CHROME_CANDIDATES))


def start_chrome(url: str, width: int) -> subprocess.Popen:
    args = [
        chrome_binary(), '--headless=new', '--disable-gpu', '--no-sandbox',
        # A headless Chrome in a user session MUST avoid the locked keyring;
        # probing it fires exit.target and stops every user service.
        '--password-store=basic',
        '--user-data-dir=/tmp/chrome-measure',
        f'--remote-debugging-port={PORT}',
        f'--window-size={width},1100',
        '--hide-scrollbars',
        url,
    ]
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def cdp_target() -> str:
    for _ in range(120):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json', timeout=1) as r:
                pages = [t for t in json.load(r) if t.get('type') == 'page']
            if pages:
                return pages[0]['webSocketDebuggerUrl']
        except Exception:
            pass
        time.sleep(0.25)
    raise SystemExit('chrome never offered a debug target')


PROBE_JS = """
(() => {
  const want = %s;
  const out = [];
  for (const sel of want) {
    const n = document.querySelector(sel);
    if (!n) { out.push({sel, missing: true}); continue; }
    const r = n.getBoundingClientRect();
    const cs = getComputedStyle(n);
    out.push({
      sel, x: Math.round(r.x), y: Math.round(r.y),
      w: Math.round(r.width), h: Math.round(r.height),
      display: cs.display, flex: cs.flex,
      visible: !!(r.width && r.height) && cs.display !== 'none' && cs.visibility !== 'hidden',
    });
  }
  return JSON.stringify({
    probe: out,
    viewport: {w: innerWidth, h: innerHeight},
    scrollH: document.documentElement.scrollHeight,
    hOverflow: document.documentElement.scrollWidth > innerWidth,
    mounted: typeof window.ZeonApi !== 'undefined' || !!document.querySelector('[data-ms-view]'),
  });
})()
"""


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    target = sys.argv[1]
    hash_, width, token = '', 1440, None
    probes = DEFAULT_PROBES
    for i, a in enumerate(sys.argv):
        if a == '--hash':
            hash_ = sys.argv[i + 1]
        elif a == '--width':
            width = int(sys.argv[i + 1])
        elif a == '--token-file':
            raw = Path(sys.argv[i + 1]).read_text()
            for line in raw.splitlines():
                if line.startswith('ZEON_SERVER_TOKEN='):
                    token = line.split('=', 1)[1].strip().strip('"\'')
        elif a == '--probe':
            probes = [p.strip() for p in sys.argv[i + 1].split(',') if p.strip()]

    if not target.startswith(('http://', 'https://')):
        target = 'file://' + str(Path(target).resolve())
    if hash_:
        target = target.split('#')[0] + hash_

    proc = start_chrome(target, width)
    try:
        sess = Session(cdp_target())
        sess.call('Runtime.enable')
        sess.call('Page.enable')
        sess.call('Network.enable')
        if token:
            sess.call('Network.setExtraHTTPHeaders',
                      {'headers': {'Authorization': 'Bearer ' + token}})
            sess.call('Security.setIgnoreCertificateErrors', {'ignore': True})
            sess.call('Page.navigate', {'url': target})
        time.sleep(2.5)
        reply = sess.call('Runtime.evaluate', {
            'expression': PROBE_JS % json.dumps(probes),
            'returnByValue': True,
        })
        raw = reply.get('result', {}).get('result', {}).get('value')
        if not raw:
            raise SystemExit('probe returned nothing: ' + json.dumps(reply)[:400])
        data = json.loads(raw)
        vp = data['viewport']
        print(f'viewport {vp["w"]}x{vp["h"]}  scrollHeight={data["scrollH"]}  '
              f'h-overflow={data["hOverflow"]}  mounted={data["mounted"]}')
        if not data['mounted']:
            print('  the page never mounted — check CSP or a script error before reading layout')
        for row in data['probe']:
            if row.get('missing'):
                print(f'  MISSING      {row["sel"]}')
                continue
            flag = '' if row['visible'] else '  <-- NOT VISIBLE'
            print(f'  {row["sel"]:34} {row["w"]:>4}x{row["h"]:<4} at ({row["x"]:>4},{row["y"]:>4}) '
                  f'{row["display"]:<12} flex={row["flex"]:<20}{flag}')
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == '__main__':
    main()
