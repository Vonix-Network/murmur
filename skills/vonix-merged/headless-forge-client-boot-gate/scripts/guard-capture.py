#!/usr/bin/env python3
"""Guarded frame capture: is a given entity ACTUALLY DRAWN in a live client?

Exists because "the renderer class is in the jar and the client didn't crash" only ever
proves non-crashing. A renderer whose render() delegates to super() draws the name tag and
nothing else, and the entity is fully invisible with a perfectly healthy log.

Every unguarded version of this measurement produced a confident wrong answer:
  * entity behind the camera      -> clean blank frame, read as "not rendering"
  * dead / unspawned player       -> death or loading screen, which STILL draws the boss bar,
                                     so the frame has the target's colour and no world
  * counting all matched pixels   -> the boss bar itself registers as a PASS

So this REFUSES to capture unless the preconditions hold, and it reports matched pixels
split into the boss-bar zone vs the body. A bar is a couple of rows spanning the width; a
silhouette spans hundreds of rows with structured left/right extents.

Usage:
  ./guard-capture.py --entity mymod:my_boss --color 0.85,0.10,0.10 \\
                     --rcon-port 25580 --rcon-pass bodtest \\
                     --player Dev --out /tmp/frame.png

Exit codes: 0 PASS, 1 FAIL (captured but nothing drawn), 2 REFUSED (preconditions unmet).

Prereqs on the host: a live Xvfb-hosted Minecraft client joined to the RCON'd server,
`xdotool`, ImageMagick's `import`, Pillow, and the RCON helper below (adapt the import).
"""
import argparse
import math
import os
import subprocess
import sys

FOV_MAX_OFFAXIS = 45.0   # degrees off the look vector
MIN_COLOURS = 200        # loading/death screens are flat
BAR_ZONE_ROWS = 32       # boss bar lives in the top of the frame
MIN_BODY_PIXELS = 150
COLOUR_TOL = 42

# --- RCON: adapt to your project's helper, or keep this minimal client ---------------
import socket
import struct
import time


class Rcon:
    def __init__(self, host, port, password):
        self.s = socket.create_connection((host, port), timeout=120)
        self._send(3, password)
        self._drain(2.0)

    def _send(self, t, payload):
        d = struct.pack("<ii", 1, t) + payload.encode() + b"\x00\x00"
        self.s.sendall(struct.pack("<i", len(d)) + d)

    def _drain(self, timeout=2.0):
        self.s.settimeout(timeout)
        outs = []
        while True:
            try:
                ln = struct.unpack("<i", self.s.recv(4))[0]
                p = b""
                while len(p) < ln:
                    chunk = self.s.recv(ln - len(p))
                    if not chunk:
                        break
                    p += chunk
                outs.append(p[8:-2].decode("utf8", "replace"))
            except socket.timeout:
                return outs
            except Exception:
                return outs

    def __call__(self, cmd, wait=1.5):
        self._send(2, cmd)
        out = self._drain(wait)
        return out[-1] if out else ""


def parse_pos(out):
    """'...data: [1.5d, 100.0d, -8.1d]' -> (1.5, 100.0, -8.1)"""
    if "[" not in out:
        return None
    body = out[out.index("[") + 1: out.rindex("]")]
    try:
        vals = [float(p.strip().rstrip("df")) for p in body.split(",")]
    except ValueError:
        return None
    return tuple(vals[:3]) if len(vals) >= 3 else None


def parse_float(out):
    if "data:" not in out:
        return None
    try:
        return float(out.split("data:")[1].strip().rstrip("f").split()[0])
    except (ValueError, IndexError):
        return None


def off_axis(player_pos, yaw, pitch, target_pos):
    """Angle between the look vector and the direction to the target, in degrees.

    Minecraft convention: yaw 0 -> +Z, yaw 90 -> -X, pitch positive -> looking down.
    Getting this wrong puts the target behind the camera and yields a blank frame.
    """
    dx = target_pos[0] - player_pos[0]
    dy = target_pos[1] - player_pos[1]
    dz = target_pos[2] - player_pos[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    if dist < 0.01:
        return 0.0, 0.0
    yr, pr = math.radians(yaw), math.radians(pitch)
    lx = -math.sin(yr) * math.cos(pr)
    ly = -math.sin(pr)
    lz = math.cos(yr) * math.cos(pr)
    dot = max(-1.0, min(1.0, (dx * lx + dy * ly + dz * lz) / dist))
    return math.degrees(math.acos(dot)), dist


def client_env():
    """Resolve DISPLAY/XAUTHORITY from the live client, not from the first Xvfb on the box."""
    out = subprocess.run(
        "P=$(pgrep -f BootstrapLauncher | head -1); tr '\\0' '\\n' < /proc/$P/environ "
        "| grep -E '^(DISPLAY|XAUTHORITY)=' | sed 's/^/export /'",
        shell=True, capture_output=True, text=True).stdout
    env = {}
    for line in out.strip().splitlines():
        if "=" in line:
            k, v = line.replace("export ", "").split("=", 1)
            env[k] = v
    return env


def frame_stats(path, rgb, tol):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    px = im.load()
    w, h = im.size
    rows, colours = {}, set()
    for y in range(h):
        c = 0
        for x in range(w):
            p = px[x, y]
            colours.add(p)
            if abs(p[0] - rgb[0]) <= tol and abs(p[1] - rgb[1]) <= tol and abs(p[2] - rgb[2]) <= tol:
                c += 1
        if c:
            rows[y] = c
    return w, h, rows, len(colours)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entity", required=True, help="entity id, e.g. mymod:my_boss")
    ap.add_argument("--color", required=True, help="renderer colour as r,g,b in 0..1")
    ap.add_argument("--player", default="Dev")
    ap.add_argument("--rcon-host", default="127.0.0.1")
    ap.add_argument("--rcon-port", type=int, default=25580)
    ap.add_argument("--rcon-pass", default="bodtest")
    ap.add_argument("--out", default="guard-frame.png")
    ap.add_argument("--tolerance", type=int, default=COLOUR_TOL)
    a = ap.parse_args()

    rgb = tuple(int(float(v) * 255) for v in a.color.split(","))
    r = Rcon(a.rcon_host, a.rcon_port, a.rcon_pass)
    env = client_env()
    wid = subprocess.run("xdotool search --name Minecraft | head -1", shell=True,
                         capture_output=True, text=True,
                         env={**os.environ, **env}).stdout.strip()

    print("=== guard: preconditions ===")
    hp = parse_float(r(f"data get entity {a.player} Health"))
    if hp is None or hp < 1.0:
        print(f"  REFUSE: {a.player} health={hp} (dead or absent) — would capture a death screen")
        return 2
    print(f"  ok {a.player} health={hp}")

    rot = r(f"data get entity {a.player} Rotation")
    yaw = pitch = None
    if "[" in rot:
        try:
            parts = [float(x.strip().rstrip("f"))
                     for x in rot[rot.index("[") + 1: rot.rindex("]")].split(",")]
            yaw, pitch = parts[0], parts[1]
        except (ValueError, IndexError):
            pass
    if yaw is None:
        print("  REFUSE: could not read player rotation")
        return 2
    print(f"  ok rotation yaw={yaw:.1f} pitch={pitch:.1f}")

    ppos = parse_pos(r(f"data get entity {a.player} Pos"))
    tpos = parse_pos(r(f"data get entity @e[type={a.entity},limit=1] Pos"))
    if not ppos or not tpos:
        print(f"  REFUSE: positions unavailable player={ppos} target={tpos}")
        return 2

    off, dist = off_axis(ppos, yaw, pitch, tpos)
    print(f"  target off-axis={off:.1f} deg, dist={dist:.1f} blocks")
    if off > FOV_MAX_OFFAXIS:
        print(f"  REFUSE: target {off:.1f} deg off-axis (> {FOV_MAX_OFFAXIS}) — behind or beside "
              f"the camera. Fix yaw (0 faces +Z; -Z needs 180), do not capture.")
        return 2

    print("\n=== capturing ===")
    subprocess.run(f"import -window {wid} {a.out}", shell=True,
                   env={**os.environ, **env})
    w, h, rows, ncol = frame_stats(a.out, rgb, a.tolerance)
    print(f"  frame {w}x{h}, {ncol} distinct colours")
    if ncol < MIN_COLOURS:
        print(f"  REFUSE: only {ncol} colours — loading/death screen, not a world view")
        return 2

    total = sum(rows.values())
    bar = sum(c for y, c in rows.items() if y < BAR_ZONE_ROWS)
    body = total - bar
    span = (max([y for y in rows if y >= BAR_ZONE_ROWS], default=0)
            - min([y for y in rows if y >= BAR_ZONE_ROWS], default=0))
    print(f"  matched: total={total}  bossbar-zone(y<{BAR_ZONE_ROWS})={bar}  body={body}"+ (f"  body y-span={span}px" if body else ""))

    if body > MIN_BODY_PIXELS:
        print("  RESULT: PASS — geometry present in the world view")
        print("  Corroborate with a vision read of the same frame before reporting.")
        return 0
    print("  RESULT: FAIL — nothing drawn outside the boss-bar zone")
    return 1


if __name__ == "__main__":
    sys.exit(main())
