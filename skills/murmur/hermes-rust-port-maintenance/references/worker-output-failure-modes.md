# Worker output that looks complete but is not

A coding worker's report describes INTENT. These are the specific shapes where
the report and the repository disagree, and each one passed a worker's own gates.
Check for all of them before merging anything.

## 1. Written but never declared

Symptom: a new module file exists with real content, the crate's tests pass, and
the code has never been compiled.

Cause: the worker created `src/thing.rs` and never added `pub mod thing;` to
`lib.rs`. The file is dead weight; the green tests are the pre-existing ones.

Check:

```bash
# every .rs file under src/ must be reachable from a `mod` declaration
for f in crates/*/src/*.rs; do
  base=$(basename "$f" .rs); [ "$base" = lib ] && continue
  grep -qE "^(pub )?mod $base;" "$(dirname "$f")/lib.rs" || echo "UNWIRED: $f"
done
```

Then force the compiler to see it: temporarily add the `mod` line and run
`cargo check`. If it does not compile, the worker's "complete" was false.

## 2. A second workspace root

Symptom: `error: multiple workspace roots found in the same workspace`.

Cause: the worker made its crate build standalone by adding its own
`[workspace]` table to the crate's `Cargo.toml`. That works in isolation and
breaks the moment the crate joins the real workspace.

Fix: delete the `[workspace]` table from the crate manifest and add the crate to
the root `members` array. Convert any version-pinned deps to `.workspace = true`
so the workspace links one copy.

## 3. A dependency the worker was forbidden to add

Symptom: the worker returns `status: blocked` with zero edits and a note that
the crate has no HTTP client / no serializer / no async runtime.

That refusal is CORRECT and is the brief working. The worker cannot add a dep
without touching the lockfile, which would collide with every sibling.

Parent action: add the dependency yourself, in the frozen base commit, before
re-dispatching. Then confirm the worker's new base includes it — a worktree cut
before that commit still cannot see the dep and will block again.

## 4. Tests that only pass in isolation

Symptom: `cargo test --workspace` shows a failure the worker never saw, or a test
flakes between runs.

Cause: fixed temp-fixture names. Concurrent workers running the same package
delete each other's directories (`os error 32`, `NotFound`, `PermissionDenied`).

Fix: fixture roots unique per process AND per call (`pid` + nanos). Then re-run
the suite three times; a real defect fails all three.

## 5. The gate that was never run

Symptom: `clippy -D warnings` fails on code already committed and pushed.

Cause: `cargo build` and `cargo test` both pass while clippy fails. Build and
test do not run lints.

Rule: run all four gates — build, test, fmt, clippy — BEFORE the commit, not
after. Common first-timers in new code:

- `needless_borrows_for_generic_args` — `ledger.rollout(&format!(...))` wants the
owned `String`.
- `redundant reference in format! argument` — `&x[..3].to_uppercase()` wants no
  `&`.
- `unwrap_used` in TEST code when the crate has a crate-level deny. Put
  `#[allow(clippy::unwrap_used, clippy::expect_used)]` on the `mod tests` block;
  a panic IS the assertion there.

## 6. Premise corrections are the highest-value field

Every brief should require a `premise_corrections` list. It audits YOUR brief for
free and frequently reveals that the reference implementation does not have the
shape you assumed:

- A reference module may be **env-driven rather than argv-driven**.
- A dataset root may be `<checkout>/tasks/<area>/<task>/`, not `<dataset>/<area>/`.
- A validator may check the **rendered prompt**, not the file paths.
- Task ids may be bare directory names, not `<profession>/task<N>`.
- A trait method may be synchronous when the real operation needs a subprocess —
  in which case returning a typed `Unimplemented` is correct and fabricating a
  result is not.

Read this field before writing the successor brief, and follow the code over the
brief when they disagree.
