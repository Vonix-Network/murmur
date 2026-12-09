#!/usr/bin/env python3
"""Two-phase console readback driver for a disposable modded Minecraft server.

Proves container/block-entity persistence across save -> clean stop -> restart.
Run it INSIDE an egress-isolated network namespace (the caller does the unshare),
one phase per invocation:

    unshare --user --map-root-user --net bash -c \
      "ip link set lo up && exec python3 console-readback-driver.py <pack> <evidence> 1"
    unshare --user --map-root-user --net bash -c \
      "ip link set lo up && exec python3 console-readback-driver.py <pack> <evidence> 2"

Args: <pack-root> <evidence-dir> <phase: 1|2> [--java PATH] [--forge-args SPEC]

Writes <evidence>/boot<N>.stdout.log, .events.jsonl, .summary.txt and prints
PHASE<N>_PASS or PHASE<N>_FAIL. Exit 0 pass, 2 fail, 3 refused-to-start.
Read the raw log for what actually happened; the summary is a convenience.
"""
import hashlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import threading
import time

LAG_WARNING = "Can't keep up"
RESPONSE_LOGGER = "] [minecraft/DedicatedServer]: "


def parse_args(argv):
    if len(argv) < 4:
        print(__doc__)
        sys.exit(3)
    pack, evid, phase = pathlib.Path(argv[1]), pathlib.Path(argv[2]), argv[3]
    java = "/usr/lib/jvm/java-17-openjdk-amd64/bin/java"
    forge_args = "@libraries/net/minecraftforge/forge/1.18.2-40.3.12/unix_args.txt"
    rest = argv[4:]
    for i, tok in enumerate(rest):
        if tok == "--java" and i + 1 < len(rest):
            java = rest[i + 1]
        if tok == "--forge-args" and i + 1 < len(rest):
            forge_args = rest[i + 1]
    if phase not in ("1", "2"):
        sys.exit(3)
    if not (pack / "world").exists():
        # Refuse rather than boot a fresh world: a new world silently converts a
        # persistence test into a boot test.
        print(f"REFUSE: no synthetic world at {pack/'world'} -- this driver tests reopen")
        sys.exit(3)
    evid.mkdir(parents=True, exist_ok=True)
    return pack, evid, phase, java, forge_args


class Server:
    def __init__(self, pack, evid, phase, java, forge_args, port_hint="127.0.0.1:25579"):
        self.pack, self.evid, self.phase = pack, evid, phase
        self.lines, self.lock, self.events = [], threading.Lock(), []
        self.proc = None
        self.log_path = evid / f"boot{phase}.stdout.log"
        self.log_path.write_text("")
        self.events_path = evid / f"boot{phase}.events.jsonl"
        self.events_path.write_text("")
        self.port_hint = port_hint
        self.cmd = [java, "@user_jvm_args.txt", forge_args, "nogui"]

    # ---- logging -------------------------------------------------------
    def _log(self, line):
        with self.lock:
            self.lines.append(line)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")

    def event(self, **kw):
        kw["t"] = time.strftime("%H:%M:%S")
        self.events.append(kw)
        with self.events_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(kw) + "\n")

    def count(self):
        with self.lock:
            return len(self.lines)

    # ---- process -------------------------------------------------------
    def start(self):
        blocked, loop = self.probe_egress()
        self.event(probe_outbound=blocked, probe_loopback=loop,
                   netns=os.readlink("/proc/self/ns/net"), driver_pid=os.getpid(),
                   level_dat_pre=self.hash_level_dat())
        self.proc = subprocess.Popen(
            self.cmd, cwd=str(self.pack), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1)
        threading.Thread(target=self._reader, args=(self.proc.stdout,), daemon=True).start()

    def _reader(self, pipe):
        for raw in iter(pipe.readline, ""):
            self._log(raw.rstrip("\n"))
        pipe.close()

    def probe_egress(self):
        """Blocked outbound + working loopback. Run before the server starts."""
        out = socket.socket()
        out.settimeout(2)
        blocked = None
        try:
            out.connect(("1.1.1.1", 443))
            blocked = "REACHABLE -- namespace is NOT isolated"
        except OSError as exc:
            blocked = f"BLOCKED {type(exc).__name__}: {exc}"
        finally:
            out.close()
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        cli = socket.socket()
        cli.settimeout(2)
        cli.connect(("127.0.0.1", port))
        srv.accept()
        cli.sendall(b"7")
        cli.close()
        srv.close()
        if not blocked.startswith("BLOCKED"):
            self.event(fatal="egress not isolated")
            sys.exit(3)
        return blocked, f"LOOPBACK OK port {port}"

    def hash_level_dat(self):
        p = self.pack / "world" / "level.dat"
        return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None

    # ---- console -------------------------------------------------------
    def wait_for(self, pred, timeout, what):
        start, seen = time.time(), self.count()
        while time.time() - start < timeout:
            with self.lock:
                for i in range(seen, len(self.lines)):
                    if pred(self.lines[i]):
                        return self.lines[i]
            time.sleep(0.25)
        raise TimeoutError(f"no line matching {what!r} within {timeout}s")

    def respond(self, command, timeout=60):
        """Send a command; return the next COMMAND-RESPONSE line.

        Two traps this closes:
          * only the DedicatedServer logger is accepted, so an asynchronous
            warning emitted inside the response window is never scored as the
            reply;
          * the lag warning is additionally skipped by text, because it is the
            warning most likely to land exactly between dispatch and response.
        """
        seen = self.count()
        self.proc.stdin.write(command + "\n")
        self.proc.stdin.flush()
        start = time.time()
        while time.time() - start < timeout:
            with self.lock:
                for i in range(seen, len(self.lines)):
                    line = self.lines[i]
                    if LAG_WARNING in line:
                        continue
                    if RESPONSE_LOGGER in line:
                        return line
            time.sleep(0.2)
        raise TimeoutError(f"no response to {command!r} within {timeout}s")

    def expect(self, command, needle, timeout=60):
        line = self.respond(command, timeout)
        if needle not in line:
            raise RuntimeError(f"{command!r} -> unexpected reply: {line}")
        return line

    # ---- phases --------------------------------------------------------
    def phase1(self, ow_pos=(256, 70, 256), ne_pos=(256, 70, 256),
               ow_marker="OW-diamond-11", ne_marker="NE-emerald-13",
               ow_count=11, ne_count=13):
        ow, ne = "execute in minecraft:overworld run ", "execute in minecraft:the_nether run "
        x, y, z = ow_pos
        extra = {}
        self.wait_for(lambda ln: "Done (" in ln, 300, "Done")
        for dim in (ow, ne):
            self.respond(dim + f"forceload remove {x} {z}", 30)
            self.expect(dim + f"forceload add {x} {z}", "Marked chunk", 30)
            # air first: setblock over an identical chest fails with
            # 'Could not set the block', which silently skips the whole item step
            self.respond(dim + f"setblock {x} {y} {z} minecraft:air", 30)
            self.expect(dim + f"setblock {x} {y} {z} minecraft:chest replace", "Changed the block", 30)
        extra["ow_merge"] = self.expect(
            ow + f'data merge block {x} {y} {z} '
                 f'{{Items:[{{Slot:0b,id:"minecraft:diamond",Count:{ow_count}b,
'
                 f'tag:{{marker:"{ow_marker}"}}}}]}}'.replace("\n", ""),
            "Modified block data", 30)
        extra["ne_merge"] = self.expect(
            ne + f'data merge block {x} {y} {z} '
                 f'{{Items:[{{Slot:0b,id:"minecraft:emerald",Count:{ne_count}b,
'
                 f'tag:{{marker:"{ne_marker}"}}}}]}}'.replace("\n", ""),
            "Modified block data", 30)
        # pre-stop reads MUST happen before any ticket is removed
        extra["ow_pre_stop"] = self.respond(ow + f"data get block {x} {y} {z} Items", 30)
        extra["ne_pre_stop"] = self.respond(ne + f"data get block {x} {y} {z} Items", 30)
        for key, marker, count in (("ow_pre_stop", ow_marker, ow_count),
                                   ("ne_pre_stop", ne_marker, ne_count)):
            line = extra[key]
            if marker not in line or f"Count: {count}b" not in line:
                raise RuntimeError(f"pre-stop readback did not match: {line}")
        for dim in (ow, ne):
            self.expect(dim + f"forceload remove {x} {z}", "Unmarked chunk", 30)
        # unload-adjacent evidence only; never claim a logged chunk unload
        extra["ow_unload_poll"] = self.respond(ow + f"data get block {x} {y} {z} Items", 30)
        extra["ne_unload_poll"] = self.respond(ne + f"data get block {x} {y} {z} Items", 30)
        self.proc.stdin.write("save-all flush\n")
        self.proc.stdin.flush()
        self.wait_for(lambda ln: "Saved the game" in ln, 240, "flush completion")
        return extra

    def phase2(self, ow_pos=(256, 70, 256), ne_pos=(256, 70, 256),
               ow_marker="OW-diamond-11", ne_marker="NE-emerald-13",
               ow_count=11, ne_count=13):
        ow, ne = "execute in minecraft:overworld run ", "execute in minecraft:the_nether run "
        x, y, z = ow_pos
        extra = {}
        self.wait_for(lambda ln: "Done (" in ln, 300, "Done")
        self.respond(ow + f"forceload add {x} {z}", 30)
        extra["ow_reopen"] = self.respond(ow + f"data get block {x} {y} {z} Items", 30)
        self.respond(ne + f"forceload add {x} {z}", 30)
        extra["ne_reopen"] = self.respond(ne + f"data get block {x} {y} {z} Items", 30)
        for key, marker, count in (("ow_reopen", ow_marker, ow_count),
                                   ("ne_reopen", ne_marker, ne_count)):
            line = extra[key]
            if marker not in line or f"Count: {count}b" not in line:
                raise RuntimeError(f"reopen readback did not match: {line}")
        for dim in (ow, ne):
            self.respond(dim + f"forceload remove {x} {z}", 30)
        return extra

    def finish(self, status, kill_sent, exit_code, elapsed, extra):
        extra["level_dat_post"] = self.hash_level_dat()
        body = [f"phase={self.phase}", f"status={status}", f"kill_sent={kill_sent}",
                f"exit={exit_code}", f"elapsed_s={elapsed:.1f}"]
        body += [f"{k}={v}" for k, v in extra.items()]
        (self.evid / f"boot{self.phase}.summary.txt").write_text("\n".join(body) + "\n")


FAIL_SIGNATURES = ("Mixin apply failed", "MixinTransformerError",
                   "Failed to start the minecraft server", "TH_MIXIN_FAILED")


def main():
    pack, evid, phase, java, forge_args = parse_args(sys.argv)
    srv = Server(pack, evid, phase, java, forge_args)
    srv.start()
    start, kill_sent, extra = time.time(), False, {}
    try:
        # fatal signatures are terminal: do not burn the readiness timeout on a
        # server that has already failed to construct
        deadline = time.time() + 300
        while time.time() < deadline:
            hit = [ln for ln in list(srv.lines) if any(s in ln for s in FAIL_SIGNATURES)]
            if hit:
                raise RuntimeError(f"fatal loader signature: {hit[0]}")
            if any("Done (" in ln for ln in list(srv.lines)):
                break
            time.sleep(1.0)
        extra.update(srv.phase1() if phase == "1" else srv.phase2())
        srv.proc.stdin.write("stop\n")
        srv.proc.stdin.flush()
        code = srv.proc.wait(timeout=180)
        srv.finish("PASS", kill_sent, code, time.time() - start, extra)
        print(f"PHASE{phase}_PASS exit={code}")
    except Exception as exc:
        kill_sent = True
        try:
            srv.proc.terminate()
            srv.proc.wait(timeout=30)
        except Exception:
            srv.proc.kill()
            srv.proc.wait(timeout=30)
        extra["error"] = f"{type(exc).__name__}: {exc}"
        srv.finish("FAIL", kill_sent, srv.proc.returncode, time.time() - start, extra)
        print(f"PHASE{phase}_FAIL {extra['error']}")
        sys.exit(2)


if __name__ == "__main__":
    main()
