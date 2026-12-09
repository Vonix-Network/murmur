# WireGuard + NFS Storage Hardening — Vonix Pattern

Session: 2026-07-21 — VonixWebserver enterprise hardening + VonixStorage setup

## Topology

```
VonixWebserver (65.75.200.189, 10.77.77.1)
  wg-vstor interface
  /mnt/vonix-storage  ← NFS mount over WG
        │
        │ WireGuard UDP encrypted tunnel
        │ interface name: wg-vstor (NOT wg-vonix-storage — 16 chars > 15 char kernel limit)
        │
VonixStorage (176.126.78.171, 10.77.77.2)
  /srv/vonix  ← NFS export (rw, no_root_squash)
  /srv/vonix/venary-service/backups/
  /srv/vonix/venary-service/uploads/
  /srv/vonix/<next-service>/...      ← per-service subdirectory pattern
```

## WireGuard interface name limit

**Kernel interface name limit is 15 characters.** `wg-vonix-storage` = 16 chars → silent failure or error on `wg-quick up`.
Use short names: `wg-vstor`, `wg-stg`, `wg-db`, etc.

## Per-service NFS directory structure

Always use `/srv/vonix/<service-name>/` subdirectories, never flat `/srv/vonix/backups/`.
Future services add their own subdirectory without touching existing ones:
```
/srv/vonix/
  venary-service/
    backups/      ← pg_dump files
    uploads/
      data/
      public-uploads/
  next-service/
    backups/
    data/
```

## NFS backup script pattern (preferred over rsync+SSH)

With NFS mounted, backup writes directly to the mount — no SSH key, no rrsync restriction,
30-day prune works naturally:

```bash
#!/bin/bash
set -euo pipefail
NFS_BASE="/mnt/vonix-storage/venary-service"
mountpoint -q /mnt/vonix-storage || { echo "ERROR: NFS not mounted"; exit 1; }
mkdir -p "$NFS_BASE/backups" "$NFS_BASE/uploads/data" "$NFS_BASE/uploads/public-uploads"
sudo -u postgres pg_dump -Fc -Z5 venary_beta > "$NFS_BASE/backups/venary_beta_$(date +%Y%m%d_%H%M%S).dump"
rsync -az --delete /var/www/VenaryService/data/ "$NFS_BASE/uploads/data/"
rsync -az --delete /var/www/VenaryService/public/uploads/ "$NFS_BASE/uploads/public-uploads/"
find "$NFS_BASE/backups" -name 'venary_beta_*.dump' -mtime +30 -delete
```

## fstab entry — NFS over WireGuard

```
10.77.77.2:/srv/vonix /mnt/vonix-storage nfs defaults,_netdev,x-systemd.requires=wg-quick@wg-vstor.service 0 0
```

`x-systemd.requires=` ensures WireGuard is up before the NFS mount is attempted at boot.

## NFS firewall (Storage side)

Only allow NFS from the WireGuard peer IP:
```bash
ufw allow from 10.77.77.1 to any port 2049 proto tcp
ufw allow from 10.77.77.1 to any port 2049 proto udp
ufw allow from 10.77.77.1 to any port 111 proto tcp   # rpcbind
ufw allow from 10.77.77.1 to any port 111 proto udp
```

Never expose NFS to the public interface.

## systemd service user + ProtectHome pitfall

When running as a non-root service user with `ProtectHome=yes`:
- `/root/.nvm/...` is inaccessible — the Node binary was installed under root's home
- Solution: install Node system-wide to `/opt/` or `/usr/local/bin/` before applying hardening

```bash
# Move Node out of root home for non-root service user
NODE_VERSION=$(node --version)
curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
apt install -y nodejs
# OR copy from nvm to /usr/local:
cp $(which node) /usr/local/bin/node
```

Verify service can start BEFORE applying `ProtectHome=yes` to ensure ExecStart path is accessible.

## SSH password auth for specific users with global password auth disabled

When `PasswordAuthentication no` is set globally, allow password for specific users via Match block:

```sshd_config
Match User OGPargon
    PasswordAuthentication yes
```

Add to `/etc/ssh/sshd_config.d/00-vonix-hardening.conf` (or equivalent drop-in).
Service reload: Ubuntu 24.04 uses `ssh` not `sshd` → `systemctl reload ssh`.

## systemd hardening unit — ReadWritePaths for strict mode

With `ProtectSystem=strict`, the service needs explicit write grants:

```ini
[Service]
ProtectSystem=strict
ReadWritePaths=/var/www/VenaryService/data /var/www/VenaryService/public/uploads /var/www/VenaryService/server/data
```

If the app writes to a path at runtime that's not listed, it gets EACCES — check journal logs.

## node_exporter — prevent public exposure

Bind to loopback only via `/etc/default/prometheus-node-exporter`:
```
ARGS="--web.listen-address=127.0.0.1:9100"
```
Do NOT open 9100 in UFW.

## Verification checklist

```bash
# WireGuard
wg show wg-vstor
ping -c 1 10.77.77.2

# NFS
mountpoint -q /mnt/vonix-storage
touch /mnt/vonix-storage/venary-service/backups/.write-test && rm $_

# Service user
ps aux | grep 'node server' | awk '{print $1}'  # should NOT be root

# systemd hardening
systemctl show venary -p NoNewPrivileges,ProtectSystem,ProtectHome,PrivateTmp

# SSH Match block
sshd -T -C user=OGPargon | grep passwordauthentication
```
