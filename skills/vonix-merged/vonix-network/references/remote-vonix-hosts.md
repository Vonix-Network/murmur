# Remote / non-`servercheap` Vonix services

Not everything under `*.vonix.network` lives on this `servercheap` box. Some subdomains are nginx reverse-proxies to **other VPSes**. Before grepping local `/var/www`, the local Pterodactyl panel, or service configs for a named server, **verify the vhost target**:

```bash
# This box's public IP
ip -4 addr show eth0 | awk '/inet /{print $2}'

# Where does the named vhost actually proxy to?
sudo grep -E "proxy_pass" /etc/nginx/sites-available/<vhost>
```

If the `proxy_pass` host is not this box's IP, the service is **remote**. Stop and tell WeedMeister — don't try to "fix it from here." Ask for: (a) the remote Pterodactyl panel URL + client API key, (b) SSH to the remote VPS, or (c) confirmation you're meant to work on a different panel.

## Verified remote map (update as discovered)

| Subdomain | Service | Remote target | Notes |
|-----------|---------|---------------|-------|
| `bmc5.maps.vonix.network` | BlueMap UI (Better MC NEOFORGE BMC5) | `http://108.181.148.40:8820` | BMC5 game server itself (NeoForge 1.21.1, by LunaPixelStudios) is also on `108.181.148.40` — not on the local Pterodactyl panel. Discord role: `<@&1486090357702791451>`. Player support channel: `<#1482839299941466263>`. |

## Locality smoke test (run BEFORE investigation)

1. `ip -4 addr show eth0` — note the local IP.
2. `sudo grep -riE "proxy_pass|<server-name>" /etc/nginx/sites-available/ | head` — find the vhost.
3. `mcp_pterodactyl_list_servers` — is the named server in the local panel? Cross-check MC version + loader against the modpack's known stack (e.g. BMC5 is NeoForge 1.21.1; if the local panel is all Forge 1.20.1, the server is elsewhere).

If steps 2 or 3 surface a non-local target, **announce the locality finding to the user and stop**. The 30 seconds spent on the smoke test saves an hour of wrong-server investigation.

## Bug-class triage on a remote-hosted server

Even when the server lives on another VPS, you can still help with **client-side** issues (input handling, GUI auto-open on hover, keybinds, render glitches, client-only mod config). The fix is a documented config toggle or client-mod removal that the player applies locally — relay it as an announcement in the per-server channel with the role ping; you don't need server access for that.

You still need remote access for: server crashes, TPS/lag, plugin/datapack errors, server-side mod config, anything in the server's `latest.log`. See `pterodactyl-game-server-ops` skill → "Client-side vs. server-side bugs" for the full split.

## VonixStorage (shared filesystem VPS)

Not an application reverse-proxy target. It is the **shared filesystem backend** for other Vonix services:

- Live consumer mount (this host): `/mnt/vonix-storage` → NFS `10.77.77.2:/srv/vonix`
- Intended use: durable tenant homes/profiles (Tectonic Agents), uploads, archives, backups
- **Not** primary disk for Postgres, live Minecraft worlds, scratch hardlink farms, or UDS sockets

Scale contract for Tecton multi-device/multi-host: tectonic-agents-dev `references/multi-storage-multi-host-placement.md`.

