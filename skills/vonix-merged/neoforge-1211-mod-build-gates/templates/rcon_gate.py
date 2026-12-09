#!/usr/bin/env python3
"""Two-boot RCON runtime gate for a NeoForge 1.21.1 mod (template).

Copy into `<mod>/tools/rcon_gate.py`, edit the CONFIG block and the ASSERTIONS section.
Standard library only. Validated pattern:

  * install the server once:  java -jar neoforge-<ver>-installer.jar --installServer .
  * this script stages the built jar, boots twice, drives commands over RCON, and writes
    evidence/server_gate.txt

Rules this harness encodes (each one previously produced a false FAIL):
  * delete latest.log at boot and scan THIS boot's captured stdout, never a stale latest.log
  * readiness timeout generous (first world creation can exceed 4 min); kill the JVM on timeout
  * RCON listener appears after `Done (…)`, so connect with a retry loop
  * kill tagged fixtures first or a previous run poisons the baseline
  * RCON returns only the value, so assert on values, not on the key you queried
  * assert the reload path too: values that survive a restart prove persistence, not just the live read
"""
from __future__ import annotations

import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------- CONFIG
ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "runtime" / "server"
EVIDENCE = ROOT / "evidence"
JAVA = r"C:/Users/<user>/.jdks/jdk-21.0.12.1+1/bin/java.exe"
NEOFORGE_VERSION = "21.1.259"
JAR_GLOB = "my_mod-*.jar"
RCON_PORT = 25585
RCON_PASS = "gateonly"
PREP_TIMEOUT = 900
# ------------------------------------------------------------------------


class Rcon:
    """Minecraft RCON, protocol 3."""

    def __init__(self, host: str = "127.0.0.1", port: int = RCON_PORT, password: str = RCON_PASS):
        last: Exception | None = None
        for _ in range(60):
            try:
                self.sock = socket.create_connection((host, port), timeout=10)
                break
            except OSError as exc:
                last = exc
                time.sleep(2)
        else:
            raise RuntimeError(f"RCON never accepted a connection: {last}")
        self._req_id = 0
        self._send(3, password)
        self._recv()

    def _send(self, kind: int, body: str) -> None:
        self._req_id += 1
        payload = struct.pack("<ii", self._req_id, kind) + body.encode("utf8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)

    def _recv(self) -> str:
        raw = self.sock.recv(4)
        if len(raw) < 4:
            raise RuntimeError("RCON closed connection")
        (length,) = struct.unpack("<i", raw)
        data = b""
        while len(data) < length:
            chunk = self.sock.recv(length - len(data))
            if not chunk:
                raise RuntimeError("RCON short read")
            data += chunk
        return data[8:-2].decode("utf8", "replace")

    def cmd(self, command: str) -> str:
        self._send(2, command)
        return self._recv()

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


_lines: list[str] = []


def log(message: str) -> None:
    print(message)
    _lines.append(message)


def prepare() -> None:
    (SERVER / "eula.txt").write_text("eula=true\n", encoding="utf8")
    props = [
        "online-mode=false",
        "level-type=minecraft:flat",
        "level-name=gateworld",
        "spawn-protection=0",
        "max-tick-time=180000",
        "view-distance=4",
        "simulation-distance=4",
        "enable-rcon=true",
        f"rcon.port={RCON_PORT}",
        f"rcon.password={RCON_PASS}",
    ]
    (SERVER / "server.properties").write_text("\n".join(props) + "\n", encoding="utf8")
    mods = SERVER / "mods"
    mods.mkdir(exist_ok=True)
    for stale in mods.glob(JAR_GLOB):
        stale.unlink()
    built = sorted((ROOT / "build" / "libs").glob(JAR_GLOB))
    if not built:
        raise SystemExit(f"no built jar matching {JAR_GLOB} in build/libs")
    (mods / built[-1].name).write_bytes(built[-1].read_bytes())
    log(f"staged {built[-1].name} ({built[-1].stat().st_size} bytes)")


def boot(label: str) -> subprocess.Popen:
    log(f"boot: {label}")
    run_log = SERVER / "logs" / f"gate-{label}.log"
    run_log.unlink(missing_ok=True)
    (SERVER / "logs" / "latest.log").unlink(missing_ok=True)
    handle = run_log.open("w", encoding="utf8", errors="replace")
    proc = subprocess.Popen(
        [JAVA, "-Xmx2G", "-XX:+UseG1GC", "@user_jvm_args.txt",
         f"@libraries/net/neoforged/neoforge/{NEOFORGE_VERSION}/win_args.txt", "nogui"],
        cwd=SERVER, stdout=handle, stderr=subprocess.STDOUT, text=True,
    )
    deadline = time.time() + PREP_TIMEOUT
    while time.time() < deadline:
        if proc.poll() is not None:
            log(run_log.read_text(encoding="utf8", errors="replace")[-2000:])
            raise SystemExit(f"server exited during startup (rc={proc.returncode})")
        try:
            text = run_log.read_text(encoding="utf8", errors="replace")
        except OSError:
            time.sleep(1)
            continue
        if "Done (" in text and 'For help, type "help"' in text:
            log("server ready")
            return proc
        time.sleep(2)
    proc.kill()
    raise SystemExit("server never reached ready state")


def shutdown(rcon: Rcon, proc: subprocess.Popen) -> None:
    rcon.cmd("save-all flush")
    rcon.cmd("stop")
    rcon.close()
    proc.wait(timeout=180)
    log("server stopped cleanly")


def main() -> int:
    EVIDENCE.mkdir(exist_ok=True)
    prepare()
    results: dict[str, tuple[bool, str]] = {}

    # ============================== ASSERTIONS: first boot ==============================
    proc = boot("first")
    rcon = Rcon()
    run_log = (SERVER / "logs" / "gate-first.log").read_text(encoding="utf8", errors="replace")
    results["mod_loaded"] = ("my_mod" in run_log, "look for the mod in the server log")

    rcon.cmd("gamerule sendCommandFeedback true")
    rcon.cmd("gamerule doMobSpawning false")
    rcon.cmd("kill @e[tag=fixture]")          # fixture hygiene: previous runs poison baselines
    time.sleep(1)
    rcon.cmd('summon minecraft:wolf 8 -60 8 {Owner:[I;1,2,3,4],NoAI:1b,Tags:["fixture"]}')
    time.sleep(1)

    sel = "@e[tag=fixture,limit=1]"
    probe = rcon.cmd(f"attribute {sel} minecraft:generic.max_health get")
    results["baseline"] = ("is" in probe.lower(), probe.strip())

    # ... drive your commands here, asserting on VALUES rcon returns ...

    shutdown(rcon, proc)

    # ============================== ASSERTIONS: reload path =============================
    proc = boot("second")
    rcon = Rcon()
    persisted = rcon.cmd(f"data get entity {sel} Health")
    results["persisted_across_restart"] = ("13" in persisted, persisted.strip())
    shutdown(rcon, proc)

    ok = True
    log("\n=== GATE RESULTS ===")
    for name, (passed, detail) in results.items():
        log(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail[:300]}")
        ok = ok and passed
    log(f"\nGATE={'PASS' if ok else 'FAIL'}")
    (EVIDENCE / "server_gate.txt").write_text("\n".join(_lines) + "\n", encoding="utf8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
