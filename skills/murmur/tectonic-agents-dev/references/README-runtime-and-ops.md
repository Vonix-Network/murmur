# Tecton runtime + VonixWebserver ops pointers

Index for agents that load `tectonic-agents-dev`:

| File | Contents |
|------|----------|
| `runtime-uuid-unit-and-sol-p1.md` | UUID unit/socket vs slug home; systemd list clears; `both` subprocess supervise; CP worker → `provision.py`; docs honesty; agent-host phase inventory |
| `vonixwebserver-fresh-reset-and-external-agent.md` | Fresh reset, cutover DNS, host hangers, external agent honesty, owner prefs |
| `/root/FinalizeTectonic.OWNER-GATES.md` | What Hermes cannot do (secrets, CF, Stripe, VPS hardware, legal) |
| `/root/FinalizeTectonic.STATUS.md` | Live floor + Sol P1 repair pin notes |

**Product unit name:** `tecton-tenant@<uuid>` (not slug-only). Socket `/run/tecton/tenants/<uuid>/hermes.sock`. Home `/opt/tecton/tenants/<slug>`.

**Verify order:** worker quiescent → pin HEAD → composed gates → independent Sol if required. Never accept RESULT alone.