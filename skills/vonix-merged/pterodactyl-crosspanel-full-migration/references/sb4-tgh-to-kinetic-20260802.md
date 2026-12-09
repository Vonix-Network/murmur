# SB4 TGH → Kinetic full copy (2026-08-02)

Owner-authorized **copy-only** migration. Source not mutated. Local Hermes = temporary staging.

## Identity

| Role | Panel | SID | UUID | SFTP | Notes |
|---|---|---|---|---|---|
| Source | TGH | `b2add802` | `b2add802-6c7f-4f34-8b5c-54e19921db07` | `jkggeawt.b2add802@us03.thegamehosting.com:2022` | Stone Block 4; already offline; disk ~10.2 GiB |
| Dest | Kinetic | `dafedb64` | `dafedb64-e322-4046-bec3-be9ea3c48fa5` | `44dkjyze.dafedb64@ca-p1-a.kineticpanel.net:2022` | Renamed to **Stone Block 4 • Vonix.Network** |

Keys: `/root/.ssh/vonix-ptero-tgh-sftp`, `/root/.ssh/vonix-ptero-kinetic-sftp`.

## Pack / runtime

- NeoForge **21.1.233** / MC **1.21.1** (`unix_args.txt`)
- Source yolk Java 25; dest set via  
  `PUT .../settings/docker-image` → `ghcr.io/kinetichosting/yolks:java_25` (204)
- Allocation after land: **`51.222.108.50:25566`**
- Dest stock tree renamed `*.pre-stock-20260802T192017Z`

## Vonix on this pack (as found)

Jars: LuckPerms-NeoForge-5.4.145, VSU neoforge mc1.21.1 1.6.1, Viscord 4.2.2, entityguardian-1.0.  
Root: `vonixguardian.db` ~40 MB.  
Config: `luckperms` (h2 db), `vonixguardian`, `vonix_server_utilities`, `viscord`.  
No separate VonixGuardian **jar** on source — not a transfer defect.

## What worked

1. Stage on **`/root/staging/...`** after NFS (`/mnt/vonix-storage`) proved unusable for SFTP multi-GB.
2. Full `get -r` then `put -r` (exit 0); ~386 jars exact match via panel `files/list`.
3. SHA-256 read-back match: ops/whitelist/eula/server.properties/unix_args/server.jar/vonixguardian.db.
4. Discord start `1533549616459681937` + complete `1533562863913013399` in channel `1517967470982463658`.
5. Local + NFS staging trees removed; receipt `/root/staging/sb4-migrate-20260802-RECEIPT.json`.

## Left open

- Dest **not started** (no boot gate this session).
- Cloudflare / `stoneblocks.vonix.network` origin — **no CF API creds** on host; public DNS = CF anycast only.
- TGH source left intact (copy-only).

## Pitfalls reinforced

- NFS staging throughput collapse.
- `sftp ls` + regex false missing jars on spaces (Cataclysm / NERB / SFM) — use API list JSON.
- Kinetic stock SB4-like mods without live world/Vonix.
- File accept ≠ boot accept ≠ DNS cutover.
