# Renaming a lineage (Zeon → Astron, ZION → ZEON, and the next one)

A product rename across a live Rust workspace is **two passes plus a boundary**,
not a find-and-replace. Skipping any of the three leaves a tree that compiles but
lies about itself, or a service that dies on its next unscheduled restart.

## 0. Measure before sequencing

Do not estimate the scope from the name count. Measure it and put the numbers in
the design record so the pass is auditable:

```bash
ls crates | grep -c '^<old>-'                                  # crate dirs
git ls-files | xargs grep -ril '<old>' 2>/dev/null | wc -l     # files touched
git ls-files '*.rs' | xargs grep -oh '<OLD>_[A-Z0-9_]*' | wc -l # env occurrences
git ls-files | xargs grep -oh '<Old>' | wc -l                  # display name
git ls-files | xargs grep -oh '~/\.<old>\|\.<old>/' | wc -l     # data paths
grep -rn '<old>-console\|<old>.service' --include='*.rs' --include='*.sh' . | wc -l
```

Report **distinct** env variables separately from occurrences — a five-figure
occurrence count over ~200 variables is a different job from 200 scattered ones.

## 1. Ordered substitution (content)

Longest form first, or the first pass rewrites `zeon-` into `astron_` and the
identifiers are unrecoverable:

```text
OLD_  -> NEW_      (env names, upper)
Old   -> New       (display name, prose)
old_  -> new_      (Rust crate idents)
old-  -> new-      (crate/package/binary names)
old   -> new       (bare)
```

Include extension-less files (`NOTICE`, `Dockerfile`, `.gitignore`) — an extension
filter silently skips them and they are exactly the files that record provenance.

## 2. Path renames (identity)

Pass 1 rewrites what a file *says*. Without pass 2 the build fails with one
`couldn't read` per embedded asset, because `include_str!("../assets/new.html")`
points at a file still called `old.html`.

- `git mv`, never copy-then-delete: history must survive.
- **Deepest-first**: renaming `crates/x` before `crates/x/src` invalidates every
  child path in the pending list.
- Beyond crate directories, remember: asset filenames, `[[bin]]` names, the
  platform package directory (`android/.../network/vonix/<old>/`), test filenames
  whose runner globs them, and `deploy/*.service` unit filenames.
- Verify with `git ls-files | grep -ci '<old>'` → 0.

## 3. Exemptions

| Path | Why exempt |
|---|---|
| `.gates/`, probe logs, lens-run records | They record what actually ran. Rewriting them falsifies gate evidence. |
| `CHANGELOG.md` history | Records what shipped under the old name. |
| **The design record describing this rename** | Its subject *is* the before/after. See the warning below — this is the exemption most easily missed and the most damaging to skip. |
| `Cargo.lock` | Cargo regenerates it. A hand-edited lockfile can name a package that no longer exists and surfaces as a corrupt-registry error, not a rename defect. |
| Generated review bundles | Safe to rename *because* they can be rebuilt. A captured artifact that cannot be regenerated is evidence, not code. |

A rename that "cleans up" a gate log has destroyed the only proof the gate ran.

### The record that describes the rename exempts itself

Prose describing the **old** state is not stale text to be normalised — it *is*
the claim. Run the mechanical pass over the document that specifies the rename and
it inverts its own history. Observed damage from exactly this:

- the retired name gets described as the retired name when it is the *new* one;
- Rule 1's substitution table collapses into identity mappings
  (`NEW_` → `NEW_`), deleting the rule's content while looking intact;
- a live deployment that has **not** been migrated is described as already
  reading the new env vars and new data path;
- an evidence index renames a checkout path that never changed;
- the section asserting a compatibility fallback ends up directly contradicting
the section below it that correctly says the fallback does not exist.

**No gate catches this.** Build green, tests green, gate logs intact — and the
record is false in six places. It surfaces only when a human reads the record
against the live system. So: exempt the file, or put an in-file marker in it, and
re-read the whole record against reality after the pass rather than trusting the
greens.

**The repair commits the same defect unless every restored fact is checked against
the host.** A rename *should* have moved the checkout directory, the systemd unit
and the data path; whether it did is a separate question answered by
`git worktree list`, `systemctl show <unit>`, and `ls` — not by the rename's
expectations. Reasoning from intent produces confident falsehoods, and a
"correction" written that way carries the defect forward under the label of a fix,
so the repair needs its own review pass. Sweep the whole document afterwards for
further instances (paths, service names, binary names) rather than fixing only the
lines that were pointed at.

## 4. The live-deployment boundary

The service unit carries the **old** env names. A binary that reads only the new
ones comes up with no bind address, no home and no TLS on its next restart — and
that restart may be a reboot nobody scheduled.

**Renaming code and migrating a live deployment's data are separate passes with
separate authority.** Do not, as part of the rename: restart the service, migrate
its data, or add a compatibility symlink. Bring the cutover as its own proposal.

## 5. The read-compat shim

What lets the rename land without the cutover:

```rust
// astron-core/src/env.rs  — reached by every env call site already
pub fn var(name: &str) -> Result<String, VarError>   // NEW_* then OLD_*
```

Callers pass the canonical suffix; the helper handles the fallback.

- Canonical name wins when both are set; no ambiguity.
- Legacy read only when canonical is absent.
- Warn **once per variable**, not per call site — hundreds of warnings are noise
  nobody reads.
- An empty `NEW_X=` reads as absent and falls through, matching blank `.env` lines.
- One module, one marker comment. A grep for the old name then finds exactly the
  shim, which makes the residue auditable rather than distributed.
- Record that removing the shim belongs to the cutover proposal, or it becomes
  permanent.

Put the helper in a crate the others already depend on. Routing `std::env::var`
through it is **mechanical substitution**; centralising config resolution is a
separate refactor and must not be smuggled into a rename.

## 6. Gates for the pass

- [ ] `git ls-files | grep -ci '<old>'` → 0 outside exemptions
- [ ] `cargo build --workspace` exit 0
- [ ] `cargo test --workspace --no-fail-fast` executed to completion, tally from the log
- [ ] `cargo fmt --all --check`, `cargo clippy --all-targets -- -D warnings`
- [ ] no mangled ident (grep for `new-_`, `new__`)
- [ ] scope numbers and both rules committed in the design record
- [ ] **the design record re-read by a human against the live system**

Run the **full** workspace test as a tracked background job. A foreground tool
timeout kills it mid-suite and leaves a partial log whose pass/fail counts look
like a complete result.

### Do not compare the totals of two bare workspace runs

`cargo test --workspace` **stops at the first failing target**, so two bare runs
are totals over *different subsets* of the suites and differencing them produces
an apparent off-by-N that is really a suite present in one run and never reached in
the other. It looks exactly like an arithmetic error in your own report and burns a
review round chasing it.

**The run, count and report rules live in `references/workspace-test-runs.md` —
follow that file for anything to do with measuring a workspace. The two points that
matter most after a rename:**

- **Never key the tally by filename.** `Running unittests src/lib.rs` appears once
  per crate, so a parser keyed by bare `src/lib.rs` collapses every crate into one
  entry — the total is silently too low **and** `0 failed` is a lie, because
  failures inside the discarded entries vanish with them. A tally reporting zero
  failures while the process exited non-zero is this bug, not a green suite.
- **Two `--no-fail-fast` runs are still not comparable if their fixture variable
  sets differ.** Missing fixture vars add failures rather than removing suites, so
  one commit can report a three-figure or a double-figure failure count purely from
  environment. State the exact set with every total.

### Prove a red test pre-existing after a rename

`git stash` no longer applies once the change is committed, and the file's *path*
may itself have moved. Read the same code at the base commit by its **old** path:

```bash
git show <base-sha>:crates/<old-name>/src/<file>.rs | grep -n '<the .expect()>'
git show <base-sha>:crates/<old-name>/tests/<suite>.rs | grep -n '<FIXTURE_VAR>'
```

If the same precondition exists there, only renamed, the failure is pre-existing
and that is the evidence to quote — stronger than a stash, and it survives commits.

### Split formatting churn out of the behaviour commit

A rename that changes crate names re-sorts every `use` block. `cargo fmt --all`
then rewrites import ordering across the tree — legitimate, but committed inside
the behaviour change it buries the real diff under hundreds of reordered lines and
makes the change unreviewable.

- Commit 1: `style:` — the re-sort alone. Verify it contains **zero** lines from
the actual change: `git diff --cached -U0 | grep -c '<new symbol>'` → 0.
- Commit 2: the behaviour change, small and readable on top.

### Put a test in the crate that owns the property, not the one with the bug

A durability/replay test written next to a transport adapter needs the runtime's
journal, which means `use astron_runtime::...` in a crate that deliberately does
not depend on the runtime. Compilation fails, and the tempting fix — add the
dependency — inverts the layering the adapter exists to keep.

The test belongs where the property lives: the journal, the replay, and `fsync`
semantics are all owned by the runtime crate, so the test goes there and the
transport keeps its narrow dependency set. Before adding an edge to make a test
compile, ask which crate owns the property being proven rather than which crate
the defect surfaced in.
