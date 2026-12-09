# Pre-investigation: confirm the server is actually on THIS host (MANDATORY)

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

Before grepping configs / pulling mods / planning a fix for a Minecraft (or any game) server the user names, **verify it's hosted on the box you're connected to.** Vonix runs services across multiple VPSes; nginx vhosts on `servercheap` regularly reverse-proxy to *other* IPs. Diving into local `/var/www`, `/etc`, or the local Pterodactyl panel before confirming locality wastes a watch and risks editing the wrong server.

Quick locality check (run BEFORE investigation):

```bash
# 1. What's this host's public IP?
ip -4 addr show eth0 | awk '/inet /{print $2}'

# 2. Does the named server have a vhost? Where does it proxy to?
sudo grep -riE "proxy_pass|<server-name>" /etc/nginx/sites-available/ | head

# 3. Is it in the local Pterodactyl panel?  (mcp_pterodactyl_list_servers)
#    — name, mc_version, loader. If none match the modpack's stack
#    (e.g. BMC5 = NeoForge 1.21.1 but local panel is all Forge 1.20.1),
#    the server is elsewhere.
```

If `proxy_pass` points at a non-local IP (e.g. `108.181.148.40:8820` for BMC5's BlueMap), **stop and tell the user the server lives elsewhere.** Ask for: (a) the remote Pterodactyl panel URL + client API key, (b) SSH to the remote VPS, or (c) confirmation you're meant to work on a different panel. Don't try to "fix it from here" — there's nothing here to fix.

**Verified host map entry:** `bmc5.maps.vonix.network` → BlueMap on `108.181.148.40:8820` — that VPS is NOT this `servercheap` box. BMC5 (Better MC NEOFORGE BMC5, NeoForge 1.21.1) game server lives there too, not on the local panel. See `vonix-network` skill for the broader service-mesh map and additional remote hosts.
