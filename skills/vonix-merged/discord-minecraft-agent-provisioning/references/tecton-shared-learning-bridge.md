# Tecton shared-learning bridge for Minecraft operator agents

## Goal

Give Venix (or any dedicated MC Discord agent) the same **tenant-agnostic** knowledge depth as Tectonic Agents’ Server Manager path, without cloning tenant homes or bypassing Tecton privacy.

## What the bridge is

Path: `/opt/vonix-shared-learning`

| Path | Contents |
|------|----------|
| `skills/` | Materialized Tecton `shared_skills` (templates preferred when present) |
| `kb/` | Materialized Tecton `kb_entries` (`crash_signature`, `howto`, `fact`, `mod_meta`) |
| `training/server-manager/` | Offline Server Manager training pack |
| `oro-ops-skills/` | Oro deep panel/modpack ops (esp. `pterodactyl-game-server-ops`) |
| `scripts/sync_tecton_shared_learning.py` | Re-export from live `tecton` DB + templates |
| `scripts/install_into_venix.py` | Install into `/root/.hermes/profiles/venix` |
| `state/manifest.json` | Counts + skill names + sync timestamp |

## Sync + install

```bash
python3 /opt/vonix-shared-learning/scripts/sync_tecton_shared_learning.py
python3 /opt/vonix-shared-learning/scripts/install_into_venix.py
# recycle Venix gateway from an EXTERNAL shell / oneshot unit (not from default Oro gateway)
```

Verify:

```bash
HERMES_HOME=/root/.hermes/profiles/venix python3 - <<'PY'
import os, json, sys
os.environ['HERMES_HOME']='/root/.hermes/profiles/venix'
sys.path.insert(0,'/usr/local/lib/hermes-agent')
from tools.skills_tool import skills_list
r=skills_list(); d=json.loads(r) if isinstance(r,str) else r
print('count', d.get('count')); print(sorted(s.get('name') for s in d.get('skills',[])))
PY
test -f /opt/vonix-shared-learning/kb/INDEX.md
systemctl is-active hermes-gateway-venix.service
```

Expect ~30 discoverable skills including:
`venix-shared-learning`, `server-manager-operations-baseline`, `server-manager-evidence-pack`, `pterodactyl-game-server-ops`, crash/modpack specialties, Guardian skills.

## Doctrine load order (SOUL)

1. `venix-shared-learning` — bridge posture + KB path  
2. `server-manager-operations-baseline` — Tecton SM doctrine  
3. `server-manager-evidence-pack` — evidence before mutation  
4. `pterodactyl-game-server-ops` — Vonix TGH/Kinetic reality + player-safe restarts  
5. Incident skills: `multi-crash-log-triangulation`, `modpack-binary-search-and-rollback`, `chunk-deadlock-mixin-fix`, VG skills as needed  

KB hits are **hypotheses** until confirmed on the live panel target.

## Export technique (durable)

Direct JSON/`COPY` of skill/KB bodies can break on encoding/CSV field limits. Working pattern used by the sync script:

1. Metadata via simple `psql -At` pipes (`name|version|category|…`).
2. Prefer Tecton template trees under `tenant-runtime/templates/skills/` when the skill name matches.
3. For DB-only bodies / each `kb_entries` row: `encode(convert_to(...::text,'UTF8'),'hex')` via `COPY … TO STDOUT`, then `bytes.fromhex(...).decode('utf-8')` and `json.loads` for KB objects.

## Gateway recycle pitfall

From inside the **default Oro gateway** session, commands that restart/stop gateways are blocked (SIGTERM would kill the caller). Do **not** embed `systemctl restart hermes-gateway-…` in long scripts run by Oro.

Working pattern:

- Write a oneshot unit (e.g. `/etc/systemd/system/venix-skill-reload.service`) whose `ExecStart` runs `systemctl try-restart hermes-gateway-venix.service` + `is-active`/`is-enabled`.
- `systemctl daemon-reload && systemctl start venix-skill-reload.service`
- Confirm unit finished successfully and Venix is `active` + `enabled`.

## Privacy / parity honesty

- Bridge exports **global** Tecton tables only (`shared_skills`, `kb_entries`) — no tenant_id, no tenant homes.
- Operator agents **read** shared learning; they do **not** promote into Tecton globals (Researcher/curator path).
- Tecton product panel-mcp (per-tenant trust/metering) ≠ Venix direct dual-panel MCP. Match **knowledge depth** + Vonix panel tools; do not claim identical SaaS effector gating.

## Empty-skills failure mode

A profile created with `--no-skills` keeps `.no-bundled-skills` and can run with MCP only. That is **not** “trained like Tectonic.” After MCP works, still install the bridge skill set + SOUL load order before calling training parity done.
