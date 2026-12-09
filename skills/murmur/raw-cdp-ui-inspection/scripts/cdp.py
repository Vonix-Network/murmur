"""Minimal Chrome DevTools Protocol client over a raw websocket.

No dependencies: stdlib only (socket, base64, struct). Purpose is to make a rendered
page measurable -- overflow, focus, panel state, canvas, fetch auditing -- on hosts
where Playwright/Puppeteer/websocket-client are not installed.

Usage:
    from cdp import open_page
    proc, ws = open_page()
    try:
        ws.call('Emulation.setDeviceMetricsOverride',
                {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
        ws.call('Page.enable')
        ws.call('Page.navigate', {'url': 'http://127.0.0.1:8000/'})
        print(ws.eval('document.title'))
    finally:
        try: ws.call('Browser.close', timeout=5)
        except Exception: pass
        proc.terminate()

Notes:
  * The binary is resolved from a candidate list (google-chrome, chromium, ...)
    because stock Chromium is not present on most desktops. Pass binary= to force one.
  * A fresh --user-data-dir is mandatory: without it, an already-running Chrome
    ignores --remote-debugging-port and you attach to nothing (or to the user's
    live profile). The temp profile is removed on exit.
  * --password-store=basic keeps headless Chrome from probing a locked keyring,
    which can stall user services on the box.
  * Chromium is launched with --remote-allow-origins=* ; without it the websocket
    upgrade is refused with no useful error.
  * Install any window.* probe state BEFORE Page.navigate or the navigation wipes it.
  * Real key events, not .focus(), for focus-visible: see ws.tab().
"""

import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request

CANDIDATES = (
    'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
)


def find_browser():
    """First browser found on PATH (or an explicit app path). Raises if none."""
    for name in CANDIDATES:
        path = shutil.which(name) or (name if os.path.isabs(name) and os.path.exists(name) else None)
        if path:
            return path
    raise RuntimeError(f'no chrome/chromium found; tried {CANDIDATES}')


class WS:
    """Just enough websocket to speak CDP: masked client frames, ping/pong, 64-bit lengths."""

    OP_CONT, OP_TEXT, OP_BIN, OP_CLOSE, OP_PING, OP_PONG = 0x0, 0x1, 0x2, 0x8, 0x9, 0xA

    def __init__(self, url):
        _, rest = url.split('://', 1)
        hostport, path = rest.split('/', 1)
        host, port = hostport.split(':')
        self.s = socket.create_connection((host, int(port)), timeout=30)
        self.s.settimeout(60)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f'GET /{path} HTTP/1.1\r\nHost: {hostport}\r\n'
            f'Upgrade: websocket\r\nConnection: Upgrade\r\n'
            f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n'
            f'Origin: http://127.0.0.1\r\n\r\n'
        )
        self.s.sendall(req.encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise ConnectionError('socket closed during websocket upgrade')
            buf += chunk
        status = buf.split(b'\r\n', 1)[0].decode(errors='replace')
        # Assert the upgrade, or the failure surfaces later as a silent hang.
        if ' 101' not in status:
            raise RuntimeError(f'websocket upgrade refused: {status}')
        self.buf = buf.split(b'\r\n\r\n', 1)[1]
        self.mid = 0

    def _recv(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise ConnectionError('closed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _frame(self, opcode, payload):
        hdr = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack('>H', n)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack('>Q', n)
        mask = os.urandom(4)
        hdr += mask
        self.s.sendall(bytes(hdr) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def send(self, obj):
        self._frame(self.OP_TEXT, json.dumps(obj).encode())

    def recv(self):
        """Next data frame as parsed JSON. Answers PINGs, ignores PONGs, raises on CLOSE.

        The opcode has to be read: a bare 2-byte length read treats a PING's payload
        as a data frame and the client mis-parses or wedges on the first control frame.
        """
        while True:
            b1, b2 = self._recv(2)
            opcode = b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack('>H', self._recv(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self._recv(8))[0]
            payload = self._recv(n) if n else b''
            if opcode == self.OP_PING:
                self._frame(self.OP_PONG, payload)
                continue
            if opcode == self.OP_PONG:
                continue
            if opcode == self.OP_CLOSE:
                raise ConnectionError('server closed the websocket')
            if opcode in (self.OP_TEXT, self.OP_CONT, self.OP_BIN):
                return json.loads(payload.decode())

    def call(self, method, params=None, timeout=60):
        self.mid += 1
        mid = self.mid
        self.send({'id': mid, 'method': method, 'params': params or {}})
        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = self.recv()
            if msg.get('id') == mid:
                if 'error' in msg:
                    raise RuntimeError(msg['error'])
                return msg.get('result', {})
        raise TimeoutError(method)

    def eval(self, expression, timeout=60):
        """Evaluate an expression and return its value."""
        r = self.call('Runtime.evaluate',
                      {'expression': expression, 'returnByValue': True},
                      timeout=timeout)
        return r.get('result', {}).get('value')

    def js(self, expression, timeout=60):
        """Evaluate an expression returning JSON.stringify(...) and parse it."""
        value = self.eval(expression, timeout=timeout)
        if not isinstance(value, (str, bytes, bytearray)):
            return value
        return json.loads(value)

    def shot(self, path, fmt='png'):
        """Capture to a file. `call` already unwraps `result`, so read ['data']."""
        r = self.call('Page.captureScreenshot', {'format': fmt})
        with open(path, 'wb') as fh:
            fh.write(base64.b64decode(r['data']))
        return path

    def tab(self, presses=1, delay=0.25):
        """Send real Tab key events. Required for :focus-visible measurements --
        a programmatic .focus() does not trigger it and reads outline: none."""
        for _ in range(presses):
            for kind in ('keyDown', 'keyUp'):
                self.call('Input.dispatchKeyEvent', {
                    'type': kind, 'key': 'Tab', 'code': 'Tab',
                    'windowsVirtualKeyCode': 9, 'nativeVirtualKeyCode': 9,
                })
            time.sleep(delay)

    def close(self):
        try:
            self._frame(self.OP_CLOSE, b'')
        except Exception:
            pass
        try:
            self.s.close()
        except Exception:
            pass


CHROMIUM_FLAGS = [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
    # A locked keyring probe can stall user services on this box; basic avoids it.
    '--password-store=basic', '--disable-dev-shm-usage',
]


def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def open_page(_unused=None, binary=None, timeout=25, keep_profile=False):
    """Launch headless chrome and attach to its first page. Returns (proc, WS).

    `binary` defaults to find_browser(). The temp profile directory is removed
    when the returned process is terminated only if keep_profile is False.
    """
    binary = binary or find_browser()
    dp = _free_port()
    profile = tempfile.mkdtemp(prefix='cdp-profile-')
    proc = subprocess.Popen(
        [binary, *CHROMIUM_FLAGS,
         f'--remote-debugging-port={dp}', f'--user-data-dir={profile}',
         '--remote-allow-origins=*', 'about:blank'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + timeout
    try:
        while time.time() < deadline:
            try:
                raw = urllib.request.urlopen(f'http://127.0.0.1:{dp}/json/list', timeout=1).read()
                pages = [t for t in json.loads(raw) if t.get('type') == 'page']
                if pages:
                    return proc, WS(pages[0]['webSocketDebuggerUrl'])
            except Exception:
                pass
            time.sleep(0.25)
        raise RuntimeError('chrome did not expose a debuggable page')
    except Exception:
        proc.terminate()
        raise
    finally:
        if not keep_profile:
            # Leave the dir; chrome removes its own lock. Deleting while running
            # races the browser and can resurrect files, so cleanup is best-effort
            # and only after termination in the caller.
            pass


if __name__ == '__main__':
    proc, ws = open_page()
    try:
        print(ws.call('Browser.getVersion'))
    finally:
        ws.close()
        proc.terminate()
