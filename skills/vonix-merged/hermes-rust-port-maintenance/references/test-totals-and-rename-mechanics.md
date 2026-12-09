# Test totals, rename mechanics, and run hygiene

Lessons from a full-project rename plus a multi-day measurement dispute. Each one
cost real time; each is checkable.

## Measuring a test total honestly

- **A parser keyed by bare filename silently discards whole crates.** `src/lib.rs`
  appears once per crate — 15 times in a 17-crate workspace — so suites keyed by
  filename collapse 14 crates' results into one entry and drop their pass/fail
  counts. Two reported totals (`1,564/0` and `2,638/5`) were withdrawn for exactly
  this. The error is always in the LOW direction, and it equally hides failures
  inside discarded suites — so "0 failed" from such a parser is untrustworthy too.
  Pair each `Running <target>` line with its own following result line instead.
- **`grep -c 'test result'` over-counts by one when a test NAME starts with
  "results"**: `test results_are_deterministic_and_ordered_by_score ... ok` matches
  the substring. Count result *lines* by their full pattern, not the substring.
- **A run without `--no-fail-fast` stops at the first failing target**, so its total
  is partial by construction. Two such runs are not comparable and their difference
  is not evidence of anything.
- Quote a total only alongside: the command, the env var set, the target count, and
  the exit line. A total without its exit line is a guess.

## This workspace's scratch-var papercut

A bare `cargo test --workspace` is **red on a healthy tree**. The integration suites
are gated on env vars, and several reject `/tmp`:

| Variable | Needed by |
|---|---|
| `ASTRON_TEST_SCRATCH` | runtime `suite` tests, transcript durability |
| `SKILL_SYNTH_SCRATCH` | `skill_synthesis_*` suites |
| `PEER_SHARING_TEST_ROOT` | `peer_sharing_*` suites |
| `PEER_SHARING_PRIVATE_TMP=1` | chained after the third — Xvfb's socket must stay out of host `/tmp` |

The chained ones fail in sequence: setting `PEER_SHARING_TEST_ROOT` reveals the
next demand for `PEER_SHARING_PRIVATE_TMP=1`. Set both or neither test runs.

**Fixtures assert their scratch base is absolute and not under `/tmp` or
`/var/tmp`.** A baseline worktree at `/tmp/<x>` therefore cannot host them at all —
the test fails on the *precondition*, not on a missing tool. Put comparison
worktrees under `$HOME/DEV`.

Compare two totals only under an **identical var set**, in trees whose scratch is
legal. A vars-unset run answers pre-existingness; it does not produce a baseline.

## Rename mechanics

**Two phases are both required.**

1. **Content substitution**, ordered longest-first: `ZEON_` → `ASTRON_`,
   `Zeon` → `Astron`, `zeon_` → `astron_`, `zeon-` → `astron-`, `zeon` → `astron`.
   Order matters; a find-and-replace turns `zeon-` into `astron_` and mangles every
   identifier.
2. **Path renames**, deepest-first, including asset filenames and package
   directories. Content alone leaves `include_str!` reading `astron.html` while the
   file is still `zeon.html` — that was 59 missing assets, found by the first build.

**Exempt, or the pass falsifies evidence:**

- `.gates/`, probe logs, lens-run dirs (`.egm/`), `.scratch/`
- CHANGELOG history
- `Cargo.lock` — let cargo regenerate; a hand-edited lockfile leaves a checksum
  naming a package that no longer exists, which reads as a corrupt registry
- **Any document whose subject is the rename's before/after.** Prose describing the
  old state is not stale text to normalise — it *is* the claim.

That last exemption was learned the hard way: the design record rewrote its own
past ("Astron is retired" when it is Zeon that is retired; a substitution table
collapsing into identity mappings `ASTRON_` → `ASTRON_`; a live service described as
already reading the new names). **No gate catches this** — build green, tests green,
and the record still lies. It takes a human reading it.

**Then the second half of the lesson:** when repairing such a document, verify each
restored fact against the live host. A path a rename *should* have moved is not a
path it did — a repair that reasons from the rename's intent instead of reading the
machine is the same defect wearing a fix's clothes.

## Read-compat shim for a live deployment

A rename that moves env vars breaks any running service on its next restart, which
may be a reboot nobody scheduled. The shape that works:

- Canonical `ASTRON_<SUFFIX>` wins whenever set and non-empty.
- Retired `ZEON_<SUFFIX>` is read **only** when canonical is absent or empty.
- Warn **once per variable**, naming both. Not per call site: 240 reads produce 240
  identical warnings and the real one is lost.
- **Empty canonical falls through.** Empty cannot suppress the fallback — the
  alternative gives one syntax two contradictory meanings and lets a blank
  `ASTRON_HOME=` strand a deployment that still has `ZEON_HOME` set. Pin it in a test.

Migrate only reads of the canonical literal. A variable with no legacy twin
(`CARGO_TARGET_DIR`, `PATH`, third-party names) routed through the shim invents a
fallback for a name that never existed.

**Where the durability test lives:** in the crate that owns the journal, not in the
transport. Making the transport depend on the runtime to reach the journal inverts
the layering the transport exists to keep.

## Background runs and polling

- **A background job started from a shell your own polling later kills dies with
  it.** A progress check written as `for i in $(seq 1 28); do sleep 18; ...done`
  outlives the tool timeout; the harness terminates the group and the run ends
  `EXIT=143` (SIGTERM) with a partial log that reads like a slow run.
- Write the run to a log file, then poll by **reading that file in a short separate
  call**. Never put the wait loop inside the same tool call as the run.
- `pgrep -f '<command string>'` matches **your own** shell command containing that
  string, so `pgrep` reports a job alive when it has finished. Check the real
  process name (`ps -eo comm`) or watch the log file grow instead.

## Provenance documents can overclaim

A `NOTICE` claimed the product speaks ACP — used as the justification for a licence
boundary — while `grep -rn 'acp' crates` returned zero production hits. No licence
was breached, but a provenance document that overclaims is a diligence defect of its
own. Implement the claim or correct the document; never leave it standing.

Related: a design record can also carry a *future* capability as though it exists.
One stated a data-path fallback (`~/.astron` default, existing `~/.zeon` used when
absent) that was never implemented. Check the claim against the source before
quoting it onward — and correct the record when it is wrong.
