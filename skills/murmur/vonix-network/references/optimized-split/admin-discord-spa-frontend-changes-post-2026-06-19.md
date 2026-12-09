# Admin / Discord SPA frontend changes (post 2026-06-19)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Edit `/var/www/VenaryService/public/...` directly. Files are served live by nginx —
no copy step, no service restart needed for frontend-only changes. Restart venary
only if the change also touches `server/`.

The old sync workflow (`sync-from-venary.sh` + `VonixAdmin/public/` + `VonixDisAdmin/public/`)
is OBSOLETE. The deploy dirs are archived under `/var/www/_archive/deprecated-sync-targets-*/`.
