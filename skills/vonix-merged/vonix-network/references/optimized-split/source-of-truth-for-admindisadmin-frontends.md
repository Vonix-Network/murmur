# Source-of-truth for admin/disadmin frontends

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

**Edit them in `/var/www/VenaryService/public/`.** That's it. nginx serves them
directly:
- `admin.vonix.network` → `admin.html` shell + `admin-pages/*` + `js/admin/*` + `css/components/admin-*.css`
- `disadmin.vonix.network` → `discord.html` shell + `js/discord/*` + `css/discord/console.css`

No copy script, no separate repo, no service restart for static-only changes.
The old `VonixAdmin/public/` and `VonixDisAdmin/public/` directories are archived
and must not be edited; their `sync-from-venary.sh` scripts are obsolete.
