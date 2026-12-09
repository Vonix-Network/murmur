# Worker slice: standalone hardened sidecar service (not a module-behind-a-gate)

Counterpart to `worker-side-isolated-verification.md` (Rust module behind a parent
`pub mod`) and `worker-subprocess-bridge-pattern.md` (glue to an existing script).
This reference is for the archetype where your worker slice is a **self-contained
service in its own directory / language**, not a module linked into the parent's
build graph.

Worked example: Tectonic Agents Wave 1 **W7** — internal hardened panel-MCP.
Contract said "control-plane or sidecar", owned path `panel-mcp/**` + one NOTES
file, expose Pterodactyl-like ops (list/info/utilization/power/backups) behind a
security policy, stub the upstream panel HTTP so tests run offline, bind
127.0.0.1. Delivered Python + FastAPI, 17 tests green, exit 0, first pass.

## When this shape applies

- The contract's owned path is a whole subdir (`panel-mcp/**`, `dashboard/**`,
  `tenant-runtime/agent/**`), NOT a `src/<module>/**` inside the parent crate.
- The contract explicitly permits a language choice ("Python or Rust — pick one",
  "Python+FastAPI is fine") or the subdir is already a distinct app.
- The slice talks to an UPSTREAM dependency (panel HTTP, Discord gateway, Stripe)
  that must NOT be contacted during unit tests.

Because the slice is standalone, the "temporarily uncomment my `pub mod`, `cargo
check`, restore md5-identical bytes" dance from `worker-side-isolated-verification.md`
does NOT apply. You own your whole build; just make it compile/typecheck/`py_compile`
and provide a runnable proof. The parent still owns cross-worker wiring (route
mounting the sidecar, systemd unit, real DB-backed resolver) — list it in NOTES.

## The recipe that landed W7 first-pass

1. **Read the contract IN FULL, then read the real schemas it references before
   writing a line.** The W7 contract cited `audit_log` (via tenant_conn) and the
   KEK-AAD envelope concept. `search_files` + `read_file` on `0001_init.sql` and
   the existing `crypto/mod.rs` gave the EXACT audit row shape
   (`tenant_id, ts, actor, tool, target, decision(allow|deny|queued), detail jsonb`)
   and the envelope scheme (random DEK per secret, KEK-wrapped, AES-256-GCM, 96-bit
   nonce prepended, AAD = `{tenant_id}:{provider}`). Mirror these shapes so the
   parent's later wiring is a drop-in, not a reconciliation.

2. **Catch contract-vs-migration drift and gate on the stricter one.** The
   SHARED-TYPES block said `trust: observe|act`; the migration enum was
   `observe|propose|act`. Gate act-tier strictly on `trust == "act"` (so both
   `observe` AND `propose` are denied) and note the discrepancy in NOTES. Don't
   silently pick one — the parent needs to know.

3. **Make every external boundary a Protocol with an injectable stub.** Define
   `PanelClient` (Protocol) + `StubPanelClient` (offline, deterministic) +
   `HttpPanelClient` (real, `httpx`). Same for the token resolver (`TokenResolver`
   Protocol + `InMemoryTokenResolver` stub + "parent swaps DB-backed") and the
   audit sink (`AuditSink` Protocol + `InMemoryAuditSink` + "parent swaps
   tenant_conn"). Tests inject stubs; the suite never opens a socket. The service
   core takes a `client_factory: Callable[[AuthedTenant], PanelClient]` so
   per-tenant scoping is structural — the client is built for ONE tenant and
   physically cannot see another's servers (`NotFound`, no existence disclosure).

4. **Keep the real HTTP client's transport import LOCAL to the method.** `import
   httpx` inside `_request`, not at module top. Then the offline test suite runs
   even before `httpx` is installed, and `py_compile` of the whole tree passes.
   (Pyright will flag the unresolved import — ignore it, it's expected until the
   parent installs deps.)

5. **Prove the exact properties the contract demands, one test per claim.** W7
   required: read passes with `panel:read`; act DENIED without `panel:act` AND
   separately without `trust=act`; cross-tenant access denied. Write one named
   test per property at BOTH layers — policy-core (no FastAPI needed) and the
   ASGI HTTP surface (`fastapi.testclient.TestClient`, `pytest.importorskip`
   so it skips gracefully if FastAPI is absent but the core proof still runs).

6. **Ship a `run_tests.sh` that self-provisions and exits 0.** Create an isolated
   `.venv` (prefer `uv venv` + `uv pip install`, fall back to `python3 -m venv` +
   pip), run `python -m py_compile $(find src -name '*.py')` as the HARD-RULE-4
   gate, then `PYTHONPATH="src:tests" python -m pytest -q`, then echo a sentinel
   line. Verify from a clean slate: `rm -rf .venv **/__pycache__ .pytest_cache &&
   ./run_tests.sh; echo EXIT=$?`.

7. **Secret hygiene is a grep-able invariant, not a vibe.** Env var NAMES only
   (`PANEL_URL`, `PANEL_KEY`, `TECTON_PANEL_KEK`) — never values. Mark the
   secret-bearing field `repr=False` (Python dataclass) so it can't leak via repr/
   logs. Errors carry no key material (`except ...: raise DecryptError() from None`).
   Prove it: `grep -rn "log.*panel_key\|print.*panel_key\|0.0.0.0" src/` returns
   nothing but docstrings. Test that a cross-tenant decrypt failure's `str(e)`
   contains neither the plaintext nor the KEK.

## Security-policy-matrix worker sub-pattern

When the slice enforces a **tier × trust × scope** authorization matrix (very
common for "hardened internal service" workers), centralize it in ONE `service.call()`
dispatch so there is a single audited chokepoint:

```
tier = READ {list,info,util,backups} | ACT {power}
READ  -> require scope panel:read
ACT   -> require scope panel:act AND tenant.trust == "act"
order: authorize -> rate-limit(per-tenant,per-tier) -> dispatch -> audit
```

Audit EVERY act attempt (allow AND every deny: scope-miss, trust-insufficient,
rate-limited, not_found/cross-tenant). Rate-limit BEFORE touching upstream. This
gives the adversarial reviewer a single method to audit instead of five endpoints.

## NOTES file must enumerate parent-wiring TODOs explicitly

The parent can't wire what it can't see. WORKER<n>-NOTES.md ended with a numbered
"Parent wiring TODO (parent-owned; NOT done by W7)" list: swap stub resolver →
DB-backed via `agent_tokens.token_hash` + `tenant_conn`; swap in-memory audit →
`audit_log` INSERT via `tenant_conn` with explicit `WHERE tenant_id = $current`;
inject real owned-server allow-list + `crypto.decrypt_secret` for PANEL_KEY;
systemd placement bound to 127.0.0.1. Plus a language-choice justification and the
required-ENV table (NAMES only). This is the same NOTES discipline as the Rust
workers, adapted to a standalone service.
