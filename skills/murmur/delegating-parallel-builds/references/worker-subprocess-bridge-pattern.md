# Worker slice = "bridge to an existing external script" — the re-validate-before-spawn pattern

Some worker slices in a disjoint-owned-paths wave are NOT "write a new subsystem
from scratch." They are **glue**: the contract explicitly says an implementation
ALREADY exists (a Python provisioner, a shell deploy script, a sibling binary) and
your job is to invoke it across a process boundary — *never reimplement it*. Real
session: Tectonic Agents Wave 1 Worker 3 (control-plane Rust) whose task was "when
a tenant becomes active, invoke the EXISTING `tenant-runtime/provision.py` as a
subprocess with `--slug <slug> --uuid <uuid>` and (only on real apply) `--apply`;
capture stdout/exit; update DB. DO NOT reimplement provisioning."

This is a recurring shape. Codify it so the next glue-worker doesn't rediscover it.

## The five load-bearing rules for a subprocess-bridge worker

1. **Read the target script IN FULL first — it is your real contract.** The
   markdown contract tells you the args; the script tells you its actual behavior:
   its exact flag names, its dry-run vs apply gate, what it prints on stdout, and
   any conventions you must mirror in the DB (e.g. `provision.py` computed
   `hermes_home=/opt/tecton/tenants/<slug>` and `service_user=tecton-<slug>` — the
   Rust side must record the SAME strings, derived independently, not parsed from
   stdout). Grep the script for `argparse`/`add_argument`, its stdout `print`s, and
   any `geteuid()`/root gate.

2. **Re-assert the security-critical grammar BEFORE spawning — never trust the
   upstream row.** The slug was validated at create time, but it feeds a
   root-capable subprocess (useradd/chown/systemd `%i`/paths). Re-validate in YOUR
   code, immediately before the spawn, and reject with a distinct error variant
   (`InvalidSlug`) so a test can prove the guard fired *before* any process was
   launched. Reimplement the grammar without pulling a new crate if you can — a
   `^[a-z0-9][a-z0-9-]{1,30}[a-z0-9]$` + no-`--` + no-reserved check is ~15 lines
   of byte scanning, no `regex` dep needed (keeps "no new deps" true; parent adds
   none). Mirror the exact reserved list + rules the script itself uses.

3. **Default to dry-run so the whole path is testable without root / without the
   real side effects.** Append the dangerous flag (`--apply`) ONLY when an apply is
   explicitly requested. The target script typically gates `--apply` behind
   `geteuid()==0` itself, so a dry-run run prints `[dry-run] …` lines and touches
   nothing. `build_args(script, slug, uuid, apply)` that pushes `--apply` only when
   `apply==true` is the seam — unit-test it directly (assert `--apply` absent in
   dry-run, present + last in apply).

4. **Split the spawn half from the DB half so the spawn is unit-testable with no
   DB.** Factor a `run_provisioner(id, slug, apply) -> Result<String>` that does
   validate + spawn + capture stdout + check exit status, and have the full
   `provision_tenant(admin_pool, …)` call it then do the `UPDATE`. Now the headline
   test — "run the bridge in dry-run against a fake slug/uuid and assert the script
   was invoked with the right args" — runs with zero Postgres: it spawns the real
   script and asserts the captured stdout contains `slug=…`, `uuid=…`,
   `apply=False`, `[dry-run]` lines, and NO `[run]` lines. Use `tokio::process::
   Command::new("python3").args(&args).output().await` and
   `String::from_utf8_lossy(&output.stdout)`.

5. **Resolve the sibling script path via `CARGO_MANIFEST_DIR`, not CWD.** The crate
   is at `<repo>/control-plane/`; the script at `<repo>/tenant-runtime/provision.py`.
   `Path::new(env!("CARGO_MANIFEST_DIR")).parent().join("tenant-runtime/provision.py")`
   is stable regardless of where `cargo test` runs from. Assert `.exists()` and
   return a `ScriptMissing(path)` error variant if not (so the test can `return`
   early / skip gracefully when run outside the monorepo).

## Idempotency for a bridge

Both halves must be safe to run twice: the target script's own steps should be
idempotent (that's its problem, documented in its docstring), and your DB write
should be a plain `UPDATE … SET status='active', hermes_home=$2, service_user=$3`
that lands the same final values on every run — not an append or a counter. Add a
`dry_run_is_repeatable` test that runs the spawn twice and asserts identical stdout
shape.

## Enum-cast the status write

When updating a Postgres enum column from Rust, cast the text param to the enum
type so PG rejects bad values: `SET status = 'active'::tenant_status`. Confirm the
enum TYPE name from the migration (here it was `tenant_status`, not `status`) — the
column name and the type name often differ.

## What goes in WORKER-N-NOTES.md for a bridge worker

- The exact parent wiring: the `pub mod <slice>;` line to add, and the call site
  (`provisioning::provision_tenant(&state.admin_pool, tenant_id, &slug, false)` on
  the tenant→active transition).
- **Deps: state "none new" explicitly** if you avoided a crate — the parent needs
  to know NOT to touch Cargo.toml. Note the runtime requirement instead (`python3`
  on PATH + the sibling script present).
- The proof: `cargo test --lib <slice>::` count, naming the spawn test and the
  bad-slug-rejected-before-spawn test specifically.
- That you temporarily added the `pub mod` gate to verify then reverted it (see
  `worker-side-isolated-verification.md`) — and how you proved the revert (md5sum,
  or a lighter `grep -c <modname> src/lib.rs` returning 0).
