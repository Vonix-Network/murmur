# Tenant runtime identity + Sol P1 pitfalls (class contract)

Canonical product identity for Tecton tenant runtimes. Learned from SuperGrok candidate `1f8b9e4` and independent Sol reject (2026-07-23), repaired toward `db1509e`.

## Identity split (must stay consistent)

| Surface | Identity | Path / name |
|---------|----------|-------------|
| systemd instance | **tenant UUID** | `tecton-tenant@<uuid>.service` |
| CP `unit_name` / `HermesClient` | **UUID** | `/run/tecton/tenants/<uuid>/hermes.sock` |
| `RuntimeDirectory` | **UUID (`%i`)** | `/run/tecton/tenants/<uuid>/` |
| HERMES_HOME / disk / user | **slug** | `/opt/tecton/tenants/<slug>`, `User=tectonic_<slug>` |
| Drop-ins | keyed by **UUID** | `/etc/systemd/system/tecton-tenant@<uuid>.service.d/` |

Template defaults still use `%i` for *both* run and home so a bare enable without drop-ins is only correct if home==`%i`. **Production always installs UUID drop-ins** from `provision.py`.

## systemd list-directive resets (Sol P1)

Drop-ins **append** list-like keys unless cleared. Generated `tenant-identity.conf` MUST emit empty resets **before** replacements:

```ini
EnvironmentFile=
EnvironmentFile=-/opt/tecton/tenants/<slug>/.env
…
ReadWritePaths=
ReadWritePaths=/opt/tecton/tenants/<slug>
BindPaths=
BindPaths=/opt/tecton/tenants/<slug>
ExecStartPre=
ExecStartPre=+/bin/chown -R tectonic_<slug>:… /opt/tecton/tenants/<slug>
ExecStartPre=/usr/bin/python3 …/runtime_health.py --home … --strict
ExecStartPre=/usr/bin/python3 …/provider_probe.py --home …
ExecStart=
ExecStart=/usr/bin/python3 …/run_runtime.py
```

### Gates that lie if incomplete

| Weak gate | What it misses |
|-----------|----------------|
| `systemd-analyze verify` on **template only** | Duplicate `ExecStart` after drop-ins |
| Drop-in content greps without composed tree | Order/clear bugs |
| Selfheal in a **separate drop-in after**.clear | Cleared `ExecStartPre=` from identity drop-in **wipes** chown if identity runs later with empty Pre |

**Required:** build temp root with template + `tecton-tenant@<uuid>.service.d/*`, then `systemd-analyze --root=… verify tecton-tenant@<uuid>.service`. Also unit-test that resets appear immediately before replacements and exactly one non-empty `ExecStart=`.

Note: `--root` verify may still fail on missing `/usr/bin/python3` / `sysinit.target` in the empty root — distinguish **duplicate ExecStart / list merge** failures (blocker) from **missing binary in chroot** (environment noise).

## `TECTON_RUNTIME_MODE=both` (Sol P1)

**Broken pattern:** start RPC in a daemon thread, then `os.execv` into Discord bot → process image replaced → RPC dies.

**Required pattern:** parent supervises **two subprocesses** (rpc server + bot), waits, forwards signals, terminates the sibling on exit. Do **not** `execv` after starting RPC in `both` mode.

Single modes may still `execv`/`execvp` (`rpc`, `bot`, `hermes` alone).

Regression: pytest that monkeys `os.execv` to hard-fail under `both`, and that proves RPC child wrote a marker while bot runs.

## Provision authority (Sol P1)

| Wrong | Right |
|-------|--------|
| Durable Rust worker installs only template, secrets under `/opt/tecton/tenants/<uuid>/` | Lookup slug → `run_provisioner(uuid, slug, apply=true)` → secrets under **slug** home `…/tenants/<slug>/secrets` → `start_tenant_unit(uuid)` → Hermes health |
| Two competing layout stories in docs | Single story: **Ring-1 = provision.py**; CP worker is a caller |

Chat path: CP already uses `HermesClient` Unix RPC when unit Active — not permanent 503-stub. Fail-honest on starting/timeout/unavailable. Runtime must bind the UUID sock via `tecton-runtime hermes_rpc_server` / `TECTON_RUNTIME_MODE=rpc|both`.

## External agent host (code inventory)

**Present (Phase-1):** `agent-host/` package, `scripts/package-agent-host.sh`, `pull_worker.py --selftest`, env names for CP URL/host token.

**Missing (do not call code-complete):** CP agent-host registry, durable remote jobs API, claim→apply poll loop production path, reverse RPC relay for remote chat, hardware VPS.

Runtime client can already use `TECTON_CONTROL_PLANE_URL` + `TECTON_AGENT_TOKEN` over HTTPS; default loopback if unset.

## Docs honesty rule

Never label local runtime “code-complete” while:

1. composed unit fails verify/start, or  
2. `both` is exec-broken, or  
3. durable worker home path conflicts with provision.py, or  
4. only phase-1 agent-host skeleton exists  

Owner-only gates live at `/root/FinalizeTectonic.OWNER-GATES.md` (secrets, CF cutover, Stripe, Agent VPS hardware, legal GO).

## Owner GET ops after code pin

1. Deploy/release candidate binary + tenant-runtime assets (pinned authority).  
2. Install template unit + daemon-reload when owner approves (do not silent host mutate if timed out).  
3. One disposable tenant: `provision.py --slug … --uuid … --apply` → unit Active → sock health → `POST /chat`.  
4. Independent Sol/re-verify on **quiescent** digest.