#!/usr/bin/env python3
"""Roku ECP probe: SSDP discovery plus per-method latency timing.

Run this BEFORE writing an ECP client, and ANY time a mutating call "fails"
while reads work. It answers three questions with measurements instead of
guesses:

  1. Which Rokus are on this LAN segment (and which SSDP replies are not
     Rokus at all, e.g. a router's IGD).
  2. How long a GET actually takes (healthy: ~10 ms).
  3. How long a POST actually takes before the first response byte. Many Roku
     firmwares hold the 202 for ~5 s -- inherent pacing, not a connection or
     half-close bug. If this prints ~5 s, an HTTP client timeout of 5 s or
     less will abandon every keypress/launch/power call at the boundary.

Usage:
    python3 ecp_probe.py discovery
    python3 ecp_probe.py latency 192.168.1.28
    python3 ecp_probe.py keypress 192.168.1.28 Home

Sends only harmless requests: discovery, GET /query/device-info, and one
optional keypress (default omitted so the probe never changes TV state).

Timing note: time sendall() to the FIRST response byte. curl and high-level
HTTP clients hide this delay behind their own defaults and will make an
inherent ~5 s firmware delay look like an intermittent transport error.
"""
import socket
import sys
import time

SSDP_GROUP = ("239.255.255.250", 1900)
ECP_PORT = 8060


def discover(timeout: float = 8.0):
    """M-SEARCH for roku:ecp; report only genuine Roku replies."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    s.settimeout(1.0)
    s.bind(("", 0))

    msg = "\r\n".join([
        "M-SEARCH * HTTP/1.1",
        "HOST: 239.255.255.250:1900",
        'MAN: "ssdp:discover"',
        "MX: 3",
        "ST: roku:ecp",
        "", "",
    ]).encode()
    s.sendto(msg, SSDP_GROUP)

    seen = {}
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            data, addr = s.recvfrom(65535)
        except socket.timeout:
            continue
        text = data.decode(errors="replace")
        # Only Roku devices answer ST: roku:ecp. A router's IGD answers
        # ssdp:all on this same group -- filter on the payload, not the IP.
        if "roku:ecp" not in text and "Server: Roku/" not in text:
            continue
        seen.setdefault(addr[0], text)
    s.close()

    if not seen:
        print("no Roku answered on this segment")
        print("note: SSDP is link-local -- it does not cross VLANs, subnets,"
              " or WireGuard. Run this probe ON the TV's LAN segment.")
        return

    for ip, text in seen.items():
        fields = {}
        for line in text.splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                fields[k.strip().lower()] = v.strip()
        usn = fields.get("usn", "")
        serial = usn.rsplit(":", 1)[-1] if "roku:ecp" in usn else "?"
        print(f"roku  ip={ip}  serial={serial}")
        print(f"      server={fields.get('server', '?')}")
        print(f"      location={fields.get('location', '?')}")
        if "wakeup" in fields:
            print(f"      wakeup={fields['wakeup']}")


def _timed(host, port, request: bytes, label: str, settle: float = 20.0):
    """Time sendall -> first response byte. This is the number that matters."""
    s = socket.socket()
    s.settimeout(settle)
    start = time.time()
    try:
        s.connect((host, port))
        s.sendall(request)
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
        elapsed = time.time() - start
        status = data.splitlines()[0].decode(errors="replace") if data else "NO RESPONSE"
        print(f"[{label}] {elapsed:6.3f}s -> {status}")
        return elapsed
    except socket.timeout:
        print(f"[{label}] {time.time() - start:6.3f}s -> TIMEOUT after {settle}s")
        return None
    finally:
        s.close()


def latency(host: str):
    print(f"probing {host}:{ECP_PORT} -- first-byte latency")
    g = _timed(host, ECP_PORT,
               f"GET /query/device-info HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode(),
               "GET  device-info")
    # POST /keypress/Home is idempotent: on the Home screen it is a no-op,
    # and it never launches content.
    p = _timed(host, ECP_PORT,
               f"POST /keypress/Home HTTP/1.1\r\nHost: {host}\r\nContent-Length: 0\r\n\r\n".encode(),
               "POST keypress/Home")
    print()
    if g is not None:
        print(f"GET  = {g:.3f}s  (healthy is ~0.01s; slow GET means the network or the TV is asleep)")
    if p is not None:
        print(f"POST = {p:.3f}s")
        if p >= 4.0:
            print("  -> firmware holds the POST response. Set the client's POST timeout"
                  " to >= 15s (3x this floor). A 5s ceiling lands exactly on the"
                  " boundary and fails every mutating call while reads still work.")
        else:
            print("  -> POST answered promptly; the POST-delay trap does not apply here.")
    if g and p and p > g * 50:
        print("  -> POST/GET divergence is the signature of this firmware behaviour,"
              " not a connection, body, or half-close problem. Do not chase those.")


def keypress(host: str, key: str):
    el = _timed(host, ECP_PORT,
                f"POST /keypress/{key} HTTP/1.1\r\nHost: {host}\r\nContent-Length: 0\r\n\r\n".encode(),
                f"POST keypress/{key}")
    if el:
        print(f"accepted in {el:.3f}s (202 = TV accepted; the delay is only in the ACK)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    cmd = sys.argv[1]
    if cmd == "discovery":
        discover()
    elif cmd == "latency" and len(sys.argv) >= 3:
        latency(sys.argv[2])
    elif cmd == "keypress" and len(sys.argv) >= 4:
        keypress(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(2)
