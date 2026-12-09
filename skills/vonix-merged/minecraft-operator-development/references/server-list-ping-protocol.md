# Java Edition server-list ping (SLP) from scratch

Use when implementing or debugging a Minecraft server-status probe yourself
instead of calling a library, or when a third-party pinger reports a server
offline that players can obviously join.

The wire protocol is small enough to implement directly and doing so removes a
dependency and a supply-chain surface. It is also easy to get subtly wrong while
still looking correct on a synthetic fixture.

## Wire sequence

```
C -> S  Handshake (0x00): protocol VarInt, host String, port u16 BE, next_state VarInt=1
C -> S  Status Request (0x00): empty
S -> C  Status Response (0x00): String  (JSON)
C -> S  Ping (0x01): i64 token          [optional but recommended]
S -> C  Pong (0x01): i64 token
```

Every packet on the wire is `VarInt(length) || body`, where `body` starts with a
`VarInt(packet_id)`.

## Rules that are each a real outage

- **String length is a VarInt, not a fixed-width integer.** Writing
  `(host.len() as i32).to_be_bytes()` emits 4 bytes; the server reads the first
  byte as the length and then desynchronises. Symptom: the connection is
  accepted, the server reads garbage, and the client sees an immediate EOF with
  no protocol error. This single mistake makes *every* ping fail while the code
  looks structurally reasonable.
- **VarInt is signed two's-complement over 32 bits, max 5 bytes; VarLong is 64
  bits, max 10 bytes.** Reject over-long encodings rather than shifting past the
  width.
- **Size caps must fit real payloads.** A status response is small for a vanilla
  server and large for a modded one: a 64x64 favicon is ~6 KB of base64 by
  itself, and a rich chat-JSON description with `extra[]` adds more. One real
  modded pack measured **18,375 bytes**. An 8 KB cap rejects working servers as
  `oversized`. Use a cap around 32 KB for the packet and a larger one for the
  JSON body, and still reject before allocating.
- **Do not consume the packet id twice.** A reader that strips the id and returns
  only the payload must have a body parser that starts at the string length. A
  parser written for a full body (skip id, then read length) will read the string
  length as a packet id and fail on every real server while passing a fixture
  that was hand-built to match the bug.
- **Strip legacy formatting codes.** Descriptions commonly arrive as
  `§5§lIntegrated Boogaloo§r §7- Unleash Antarchy`. Render `§` +
  next-char as formatting, or the MOTD shows raw escape glyphs in your UI.
- **Description may be a string or a chat-JSON object.** Handle both: a plain
  string, or `{text, extra:[{text},...]}` recursively concatenated.
- **`players.sample` is optional and frequently absent** when the server hides
  it. Absence means unknown, never zero players.

## Verify against a live server, not only fixtures

A green unit suite proves the encoder round-trips its own decoder. It does not
prove the server accepts your bytes. Always finish with one real probe and print
the decoded fields:

```python
import socket, struct, json

def varint(n):
    out, n = b"", n & 0xFFFFFFFF
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | 0x80]) if n else bytes([b])
        if not n:
            return out

def pkt(pid, payload):
    body = varint(pid) + payload
    return varint(len(body)) + body

host, port = "example.vonix.network", 25722
s = socket.create_connection((host, port), 4); s.settimeout(4)
hs = varint(47) + varint(len(host)) + host.encode() + struct.pack(">H", port) + varint(1)
s.sendall(pkt(0x00, hs) + pkt(0x00, b""))

def rv(sock):
    n = shift = 0
    while True:
        v = sock.recv(1)[0]
        n |= (v & 0x7F) << shift
        if not v & 0x80:
            return n
        shift += 7

body = b""
ln = rv(s)
while len(body) < ln:
    body += s.recv(ln - len(body))
```

Then decode `VarInt id`, `VarInt strlen`, `JSON`. Compare the reported
`players.online` and `version.protocol` against what the panel says.

The handshake `protocol` value is only used for display compatibility; sending a
plausible modern value (e.g. `767` for 1.21.1, or the legacy `47`) works against
most servers. Do not claim it detects the server version — read
`version.name`/`version.protocol` from the response instead.

## Address resolution

- A `host:port` in a listing usually has **no SRV record**; attempt SRV first,
  fall back to a plain A/AAAA lookup on the bare host. Never fail the ping
  because the SRV lookup found nothing.
- Do a raw TCP reachability check (`/dev/tcp` or a socket connect) alongside the
  protocol probe when diagnosing: `TCP_OK` + protocol EOF isolates the problem to
  the handshake, while `TCP_FAIL` is network, DNS, firewall, or a stopped server.
- Bedrock is RakNet over UDP with a completely different offline-query format.
  Do not attempt a Java TCP handshake against a Bedrock port and report the
  result as "offline"; return a distinct typed error instead.

## Anti-patterns

- Reporting a server offline because your packet cap was too small.
- Seeding a cached player count and presenting it as live. An unreachable server
  has an unknown count; render OFFLINE with no number.
- Pinging only some cards in a list. Seed every entry's probe on load, not only
  the ones the user has navigated to.
