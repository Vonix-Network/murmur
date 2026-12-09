# Playerdata NBT surgery (offline, file returned to owner)

Use when the owner hands over a `.dat` / playerdata file and asks for a position, dimension, or other field change — or when a live change can only be done by editing NBT. The deliverable is a valid file back in chat, plus a diff and preservation report. Nothing on any server is touched.

## Before you edit: prove the serializer is transparent

Never edit blind and hope the library rewrites the file faithfully. Confirm a clean round-trip first:

```python
import nbtlib, gzip, io
f = nbtlib.load('original.dat')
buf = io.BytesIO(); f.write(buf, byteorder=f.byteorder)
raw = buf.getvalue()
orig = gzip.decompress(open('original.dat','rb').read())
n = min(len(raw), len(orig))
assert len(raw) == len(orig), (len(raw), len(orig))
i = 0
while i < n and raw[i] == orig[i]:
    i += 1
print('first divergence at byte', i, 'of', n)   # i == n means byte-identical
```

A pure re-serialize must reproduce the original **uncompressed** stream byte-for-byte (first divergence at end-of-stream is fine). If it does not, that nbtlib build is lossy for this file's `DataVersion` — do not proceed by editing and re-saving; patch bytes in place instead, or hand the constraint back to the owner. This check is cheap and it is the only thing that separates "I edited two fields" from "I rewrote 94 tags and hoped".

## Reading the file

Gzip NBT, root tag `0x0a`, root name `""`. Pull the fields that decide both the edit and the report: `Pos`, `Dimension`, `SpawnX/Y/Z`, `SpawnDimension`, `Rotation`, `Motion`, `FallDistance`, `OnGround`, `Health`, `foodLevel`, `XpLevel`, `XpTotal`, `Inventory`, `EnderItems`, `DataVersion`, `LastDeathLocation`, `UUID`.

### `UUID` is an IntArray, not 16 bytes

Minecraft stores it as 4 signed big-endian int32s. `uuid.UUID(bytes=...)` on that raises `ValueError: bytes is not a 16-char string`. Correct decode:

```python
import struct, uuid as U
b = b''.join(struct.pack('>i', int(i)) for i in f['UUID'])
print(U.UUID(bytes=b))          # -> canonical player UUID
print(U.UUID(bytes=b).hex)      # -> no-dash form used in filenames
```

Use it to name the output `<uuid>.dat` so it drops straight into `/world/playerdata/`, and to match against `/usercache.json` when you do need the player's name.

## Editing

```python
from nbtlib.tag import Double, Float, String, Byte, List as NList
f['Pos'] = NList[Double]([Double(300.0), Double(68.0), Double(300.0)])
f['Dimension'] = String('minecraft:overworld')
```

- **`Pos` and `Dimension` are one unit.** Writing overworld coordinates while leaving `Dimension: <mod>:generated_...` puts the player at those coordinates in the wrong world — a worse outcome than not editing at all. Change them together, and say which dimension id you set.
- **Write exactly the numbers the owner gave.** "300 68 300" means `300.0 / 68.0 / 300.0`. Do not silently recenter to block middle (`300.5`) — that is a different request, and an unreported rounding is indistinguishable from a bug. If you do recenter, state it.
- **Leave the resting-state fields unless asked.** `Motion`, `FallDistance`, `OnGround` can stay as they are; the game settles the player on join. Do not set `OnGround=1` to "look tidy" — you did not check the block at that Y.
- **Never guess a safe Y.** If the target Y may be inside terrain, write it anyway and say the client will push the player out on join; that is honest, a guessed Y is not. Do not substitute a nearby safe Y you did not verify — that is a silent coordinate change.
- **A position edit does not move a respawn point.** `SpawnX/Y/Z` and `SpawnDimension` are separate fields; if the owner means "their spawn is set there", change those too and say so. Moving `Pos` alone leaves the bed/anchor respawn where it was.
- **Leave `LastDeathLocation` alone** unless the owner asked for it. It is a death record, not a position.

## Writing the artifact

Write the NBT yourself and gzip it with a fixed header instead of calling `File.save()`:

```python
buf = io.BytesIO(); f.write(buf, byteorder=f.byteorder)
import gzip
with open(out_path, 'wb') as fh:
    with gzip.GzipFile(filename='', fileobj=fh, mode='wb', mtime=0, compresslevel=9) as gz:
        gz.write(buf.getvalue())
```

`File.save()` embeds the destination filename and the current mtime in the gzip header and uses the default level, so identical edits produce different bytes on different runs. Harmless to Minecraft, but it makes the sha256 you report unreproducible and the artifact harder to diff. Keep the output named `<uuid>.dat`.

## Verification report (all of it, every time)

1. `gunzip` clean, root tag `0x0a`.
2. Key set identical to the source (report the count, e.g. 94/94) — no tag added or dropped.
3. Field diff is **exactly** the intended keys, printed old → new.
4. Preserved and stated explicitly: `UUID`, `Inventory`/`EnderItems` counts, `Health`, `foodLevel`, `XpLevel`, `XpTotal`, spawn point, and the pack's mod data blocks.
5. sha256 of input and output, plus byte sizes.
6. Keep an untouched `original.dat` copy beside the artifact so the owner can diff or revert.
7. Say which server versions the file is for — see below — and that no upload, panel write, console command, or restart was performed.

## Which server does this file belong to?

`DataVersion` pins the Minecraft version and the mod namespaces inside the NBT pin the pack. If the panel's live `<uuid>.dat` for the same player has a different `DataVersion` and size, the attached file is **not** that server's copy — say so plainly rather than naming a destination. (A 1.21.1 file handed over while the panel's copy is a 1.20.1 Forge file is a different install, not a stale save.)

## Sibling files stay stale

`.dat_old` and `.cosarmor` sit next to the main file and are not updated by this edit. If the owner applies the file to a server, replace or refresh `.dat_old` too — Minecraft can fall back to the `_old` copy, which would resurrect the pre-edit position. Report siblings you did not touch.
