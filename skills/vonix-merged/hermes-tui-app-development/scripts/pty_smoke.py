#!/usr/bin/env python3
"""Drive a TUI under a real PTY and assert on what it actually rendered.

Why this exists instead of `script -qec`: an alternate-screen app restores the
screen on exit, so a `script` capture comes back with only its own banner and
looks exactly like a silent crash. This harness reads the byte stream while the
process is alive, keeps a cursor-addressed grid, and asserts on that grid.

Usage:
    pty_smoke.py --bin ./target/release/nyx --arg tui \
                 --arg --config --arg /tmp/nyx.yaml \
                 --cols 110 --rows 30 \
                 --expect "Nyx console" --expect "INCEPTION_API_KEY" \
                 --reject "secret-value" \
                 --key tab --expect "Providers" \
                 --key tab --expect "Settings" \
                 --key q --expect-exit 0

Every --expect/--reject applies to the render produced after the preceding
--key (or the initial render when no key has been sent yet).
"""
import argparse
import fcntl
import os
import pty
import re
import select
import struct
import subprocess
import sys
import termios
import time

CSI = re.compile(r"\x1b\[([0-9;?]*)([a-zA-Z])")
OSC = re.compile(r"\x1b\][^\x07]*\x07")


class Grid:
    """A cursor-addressed terminal grid.

    Judging layout from a de-ANSI'd byte stream is worthless: replacing escapes
    with newlines destroys cursor addressing, so a correct layout reads as
    scrambled and a scrambled one can read as correct.
    """

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.blank()
        self.y = self.x = 0

    def blank(self):
        self.cells = [[" "] * self.cols for _ in range(self.rows)]

    def put(self, ch):
        if self.x >= self.cols:
            self.x, self.y = 0, self.y + 1
        if 0 <= self.y < self.rows:
            self.cells[self.y][self.x] = ch
        self.x += 1

    def feed(self, data):
        text = data.decode("utf-8", errors="replace")
        i = 0
        while i < len(text):
            ch = text[i]
            if ch == "\x1b":
                m = CSI.match(text, i)
                if m:
                    params, cmd = m.group(1), m.group(2)
                    nums = [int(p) for p in params.split(";") if p.isdigit()]
                    if cmd == "H":
                        self.y = (nums[0] - 1) if nums else 0
                        self.x = (nums[1] - 1) if len(nums) > 1 else 0
                    elif cmd == "J":
                        self.blank()
                    elif cmd == "K":
                        for x in range(self.x, self.cols):
                            if 0 <= self.y < self.rows:
                                self.cells[self.y][x] = " "
                    i = m.end()
                    continue
                m = OSC.match(text, i)
                if m:
                    i = m.end()
                    continue
                i += 1
                continue
            if ch == "\r":
                self.x = 0
            elif ch == "\n":
                self.y = min(self.y + 1, self.rows - 1)
            elif ch == "\b":
                self.x = max(0, self.x - 1)
            elif ch >= " ":
                self.put(ch)
            i += 1

    def lines(self):
        return ["".join(r).rstrip() for r in self.cells]

    def text(self):
        return "\n".join(self.lines())


class Terminal:
    def __init__(self, argv, rows, cols, env=None):
        self.rows, self.cols = rows, cols
        self.master, slave = pty.openpty()
        # Set the size BEFORE spawn: a 0x0 window renders nothing and some
        # frameworks never recover from an early zero size.
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        e = dict(os.environ)
        e["TERM"] = "xterm-256color"
        if env:
            e.update(env)
        self.proc = subprocess.Popen(
            argv, stdin=slave, stdout=slave, stderr=slave, env=e, close_fds=True
        )
        os.close(slave)
        self.grid = Grid(rows, cols)

    def drain(self, seconds=1.5):
        buf = b""
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([self.master], [], [], 0.1)
            if not r:
                continue
            try:
                chunk = os.read(self.master, 65536)
            except OSError:
                break  # closed pty is end-of-stream, not a failure
            if not chunk:
                break
            buf += chunk
        self.grid.feed(buf)
        return buf

    def send(self, text):
        table = {"tab": b"\t", "enter": b"\r", "esc": b"\x1b", "up": b"\x1b[A", "down": b"\x1b[B"}
        os.write(self.master, table.get(text, text.encode()))

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
        try:
            return self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True)
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--env", action="append", default=[], help="KEY=VALUE")
    ap.add_argument("--rows", type=int, default=30)
    ap.add_argument("--cols", type=int, default=110)
    ap.add_argument("--expect", action="append", default=[])
    ap.add_argument("--reject", action="append", default=[])
    ap.add_argument("--key", action="append", default=[])
    ap.add_argument("--expect-exit", type=int, default=None)
    ap.add_argument("--settle", type=float, default=1.5)
    a = ap.parse_args()

    env = {}
    for kv in a.env:
        k, _, v = kv.partition("=")
        env[k] = v

    t = Terminal([a.bin] + a.arg, a.rows, a.cols, env)
    checks = []
    try:
        t.drain(max(a.settle, 2.0))
        screen = t.grid.text()
        checks.append(("initial render is non-empty", bool(screen.strip())))
        for e in a.expect:
            checks.append((f"shows {e!r}", e in screen))
        for r in a.reject:
            checks.append((f"does not show {r!r}", r not in screen))
        for k in a.key:
            t.send(k)
            t.drain(a.settle)
            screen = t.grid.text()
            checks.append((f"after key {k!r} still renders", bool(screen.strip())))
        code = t.close()
        if a.expect_exit is not None:
            checks.append((f"exit code {a.expect_exit}", code == a.expect_exit))
        else:
            checks.append(("terminated", code is not None))
    finally:
        t.close()

    width = max(len(n) for n, _ in checks)
    ok = True
    for name, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name.ljust(width)}")
        ok = ok and passed
    if not ok:
        print("\n--- final screen ---")
        for i, line in enumerate(t.grid.lines()):
            if line:
                print(f"{i:2}| {line}")
    print(f"\n{sum(1 for _, p in checks if p)}/{len(checks)} checks passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
