#!/usr/bin/env python3
"""Template: one-shot safe Pterodactyl server-update orchestrator.

Copy to /tmp/<server>-update.py and fill in the TODO constants. The point is to
prethink the whole safe path once instead of ad-hoc tool/script fragments.

Required phases:
1. discover/verify identity and state;
2. stop/kill only when authorized and justified;
3. back up every file before editing;
4. perform idempotent file/level.dat/startup changes;
5. start once and watch to Done or fatal marker;
6. print remote backup paths and changed files.
"""
import os, json, urllib.request, urllib.parse, time, uuid, sys
from pathlib import Path

SID = "TODO_SERVER_ID"
PANEL_URL = os.environ["PTERODACTYL_PANEL_URL"]
API_KEY = os.environ["PTERODACTYL_CLIENT_API_KEY"]
TS = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
WORK = Path(f"/root/staging/server-update-{SID}-{TS}")
WORK.mkdir(parents=True, exist_ok=True)
HDR = {"Authorization": f"Bearer {API_KEY}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"}

FATAL_MARKERS = [
    "Failed to load datapacks",
    "Overworld settings missing",
    "Crash Report UUID",
    "Exception in thread \"main\"",
    "Missing or unsupported mandatory dependencies",
    "ModLoadingException",
]
SUCCESS_MARKERS = ["Done (", "For help, type"]


def api(path, data=None, method=None, timeout=90):
    headers = dict(HDR)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{PANEL_URL}/api/client/servers/{SID}{path}", headers=headers, data=body, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        return resp.status, json.loads(raw) if raw else {}


def resources():
    return api("/resources")[1]["attributes"]


def power(signal):
    status, _ = api("/power", {"signal": signal}, method="POST")
    print(f"POWER {signal}: HTTP {status}", flush=True)


def list_files(directory):
    return [x["attributes"] for x in api("/files/list?directory=" + urllib.parse.quote(directory))[1].get("data", [])]


def download(remote, local):
    signed = api("/files/download?file=" + urllib.parse.quote(remote))[1]["attributes"]["url"]
    data = urllib.request.urlopen(urllib.request.Request(signed, headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read()
    Path(local).write_bytes(data)
    print(f"DOWNLOAD {remote} -> {local} ({len(data)} bytes)", flush=True)
    return data


def upload(local, remote_dir, filename=None):
    filename = filename or Path(local).name
    signed = api("/files/upload")[1]["attributes"]["url"] + "&directory=" + urllib.parse.quote(remote_dir, safe="")
    boundary = "----HermesBoundary" + uuid.uuid4().hex
    data = Path(local).read_bytes()
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{filename}\"\r\n"
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(signed, data=body, headers={"User-Agent": "Mozilla/5.0", "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=240) as resp:
        print(f"UPLOAD {local} -> {remote_dir}/{filename}: HTTP {resp.status}", flush=True)


def latest_log():
    signed = api("/files/download?file=" + urllib.parse.quote("/logs/latest.log"))[1]["attributes"]["url"]
    return urllib.request.urlopen(urllib.request.Request(signed, headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read().decode("utf-8", "replace")


def ensure_offline(allow_kill=False):
    state = resources()["current_state"]
    print("STATE", state, flush=True)
    if state == "offline":
        return
    if allow_kill:
        power("kill")
    else:
        power("stop")
    for i in range(60):
        time.sleep(2)
        state = resources()["current_state"]
        print("WAIT_OFFLINE", i, state, flush=True)
        if state == "offline":
            return
    raise SystemExit("ABORT: server did not go offline")


def backup_remote(remote):
    local = WORK / remote.strip("/").replace("/", "__")
    download(remote, local)
    backup_name = f"{Path(remote).name}.pre-update-{TS}"
    upload(local, str(Path(remote).parent), backup_name)
    return local, str(Path(remote).parent / backup_name)


def watch_boot(max_polls=60):
    for i in range(max_polls):
        time.sleep(10)
        r = resources()
        print(f"POLL {i} state={r['current_state']} memMB={r['resources']['memory_bytes']//1024//1024} uptime={r['resources']['uptime']}", flush=True)
        log = latest_log()
        tail = "\n".join(log.splitlines()[-80:])
        print(tail, flush=True)
        if any(marker in log for marker in SUCCESS_MARKERS):
            print("RESULT BOOT_SUCCESS", flush=True)
            return 0
        if i >= 2 and any(marker in tail for marker in FATAL_MARKERS):
            print("RESULT BOOT_FATAL", flush=True)
            return 2
    print("RESULT BOOT_TIMEOUT", flush=True)
    return 3


def main():
    # TODO: verify SID/name/panel/root listing and player-safety before mutation.
    # TODO: stage/download new pack and perform local boot before prod swap.
    # TODO: call backup_remote() for every file being changed.
    # TODO: perform idempotent file renames/uploads/datapack migration/startup fix.
    # TODO: start and watch.
    raise SystemExit("Template only: fill TODOs before running")


if __name__ == "__main__":
    sys.exit(main())
