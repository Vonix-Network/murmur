---
name: hermes-rust-port-maintenance
description: Maintain the Hermes x Harness2 Rust system.
license: MIT
author: Venix Agent
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/hermes-rust-port-maintenance sha256:dd24ddf6728c6408; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Maintaining the Hermes Rust port against upstream

For candidate/baseline adjudication, read `references/workspace-test-runs.md`. For an apparent tool gap, read `references/agent-capability-and-tools.md`: trace the effective registry and prove required behavior before duplicating an existing mechanism. For native window evidence, see `references/desktop-build-and-preview.md`.

## What the port is

The system is **Hermes × Harness²** — two lineages fused, not a pure port:

| Item | Value |
|---|---|
| Source of truth | private repo `Vonix-Network/zeon` — **the remote is authoritative; any host checkout is only a working copy** (verified 2026-11-02; the older `Vonix-Network/hermes-rust-port` name and `port/wave-integration` branch are historical predecessors) |
| Default branch | **`main`** (verified 2026-11-02; carries the YAML-providers restore, live HUD, install.sh, parity audit docs). Verify, do not assume. |
| Working tree on the current host | `/home/vibegonex/DEV/zeon` (Ubuntu/Pop!_OS; old cacheos `/home/pargon/build/f6` is dead) |
| Workspace | 16 `zeon-*` crates: agent, android, bench, cli, config, core, desktop, discord, harness, protocol, provider, runtime, server, skills, tools, transport |
| Acceptance profile | `HERMES-RUST-PARITY-MIN-SERVER-V1` (risk class R3) |
| Runtime authority | `NousResearch/hermes-agent` |
| Method authority | `google-research/harness2` (Apache-2.0) |
| Reference only, never authority | `Lumio-Research/hermes-agent-rs` |

**Never describe this as a 1:1 Hermes port.** It is a Hermes runtime plus a
Harness² harnessing layer. Read the port's own `README.md` status table before
answering any "is it done" question — it lists what is and is not implemented.

Research pins from the original port session live under the WSL archive at
`…/hermes/wsl-archive-20261017/migrate/hermes-rust-port-20261016/`:
`pins/session-pin-v2.json` (the live pin), `research/parity/parity-matrix.md`,
`research/parity/upstream-docs-and-drift.md`,
`research/minimum-server/minimum-server-profile.md`. Read those before
re-deriving parity scope from scratch.

## Step 0 — establish lineage before reading or editing anything

A working tree on disk is not evidence of what is committed. Skipping this fails
silently in two ways: you edit an unversioned snapshot and fork the lineage, or
you quote a branch name from a document and compare against the wrong branch.

```bash
gh api "repos/<owner>/<repo>" --jq '{default: .default_branch, pushed: .pushed_at}'
gh api "repos/<owner>/<repo>/branches?per_page=100" \
  --jq '.[] | "\(.name)\t\(.commit.sha[0:10])"'
```

The **default branch is frequently not the integration branch** on a
lane-per-crate repo, so `gh repo clone` without `--branch` lands somewhere other
than the integration line. Always pass `--branch <integration>` explicitly.

### Is the local tree ahead, behind, or diverged?

A snapshot directory with no `.git` cannot answer this. Compare it against the
remote branch rather than trusting a status file or a prior report:

```bash
gh repo clone <owner>/<repo> /tmp/compare -- --depth 1 --branch <integration>
diff -rq <local-tree>/crates /tmp/compare/crates | grep '^Only in <local-tree>'   # only-local
diff -rq <local-tree>/crates /tmp/compare/crates | grep '^Only in /tmp/compare'   # only-remote
diff -rq <local-tree>/crates /tmp/compare/crates | grep '^Files' | wc -l          # differing common
```

Read the three numbers together:

| Only-local | Only-remote | Differing common | Verdict |
|---|---|---|---|
| many | 0 | many | local is a superset — uncommitted work, nothing lost |
| 0 | many | many | local is stale — pull before editing |
| many | many | many | genuinely diverged — reconcile deliberately, never overwrite |

**A backup branch is a signal, not a solution.** A branch named `wip/pre-reset-*`
(or any `backup` / `before-migration` name) means a host was wiped and someone
swept uncommitted work into a branch. Read its newest commit message — it names
what was NOT committed on the branch you thought you were working on. The
snapshot on disk may still be newer than that branch, so compare, do not assume
recovery happened.

### Before editing an unversioned tree

`git init`, commit the current tree as a baseline, push it to a recovery branch,
and only then make changes. An unversioned tree holding the only copy of real
work is the actual risk — get it off the single disk first. Report the gap to the
owner before spending effort reconciling branches; which tree is authoritative is
their call, not an inference from mtimes.

## Step 1 — measure drift before doing anything else

Drift is a number, not an impression. Get it from the live remote, not from memory.

```bash
cd "$HOME/AppData/Local/hermes/hermes-agent"   # the upstream checkout
LOCAL=$(git rev-parse HEAD); echo "local pin: $LOCAL"
timeout 120 git fetch origin main
git ls-remote origin refs/heads/main            # authoritative remote head
UP=$(git ls-remote origin refs/heads/main | awk '{print $1}')
git rev-list --left-right --count "$LOCAL"..."$UP"   # left=local-only, right=upstream-ahead
git diff --stat "$LOCAL".."$UP" | tail -20
git log --oneline "$LOCAL".."$UP" | head -20
```

Classify the drift before reacting:

| Shape | Meaning | Action |
|---|---|---|
| Upstream ahead, changes in **non-ported** areas (desktop app, docs, website) | Inert for the port | Record, do not port |
| Upstream ahead, changes in **ported** areas (`agent/`, `tools/`, `hermes_state.py`, provider resolution) | **Real parity work** | Open a port wave |
| Local ahead, upstream behind | Local-only fork | Decide deliberately whether to upstream it back |

**Classify doc-only and desktop-only changes against the requested product surface before excluding them.** The owner targets whole-product Hermes functionality, including desktop workflows; a change outside an earlier port scope can therefore be relevant. Commit count alone is not a work estimate.

### Worked example (measured)

```text
local pin : bf0203a794a07aac3ff764972ab9087baa4e4f4e   (v0.22.5)
upstream  : 4ea8d23cc9f527332ccb1d55359b27741b6ea51b   (origin/main)
counts    : 0 local-only, 784 upstream-only
diff      : 1,213 files, +39,134 / -28,321 — dominated by docs/ and skills/ trees
```

The headline "784 commits behind" is true and nearly meaningless for port work.
Always report the *ported-area* impact alongside the raw count.

## Step 2 — re-pin before an implementation wave

A wave must build against a frozen upstream SHA. Pin it explicitly:

1. Record the SHA, tag, and date in the port's pin file (successor pin, never an
   in-place edit of the old one).
2. Note the files that changed in ported areas and which crate each maps to.
3. Only then dispatch workers — see `parallel-crate-build-waves`.

**Staleness rule:** a live upstream SHA must be re-read at the start of every
wave. An upstream SHA recorded in a brief is a claim; `git ls-remote` is the
evidence. The upstream repo may also need `git fetch` before it can answer
correctly — an unfetched local clone reports a stale head.

## Step 3 — decide scope honestly

Priority order from the original research (`upstream-docs-and-drift.md`). Port in
this sequence, because each depends on the one before:

1. Unify every state path through `HERMES_HOME` / profile scope.
2. Port the memory schema exactly (add/patch/remove, batches, budgets, approvals).
3. Expand MCP config/runtime to the documented named-server schema.
4. Match cron persistence and delivery semantics.
5. Gateway recovery as a durable state machine.
6. Configuration precedence (CLI > `config.yaml` > `.env` > defaults).
7. Keep the upstream pin current.

Known ported-area gaps that break parity if ignored:

- Provider/tool calls must use `hermes_transport::provider_wire` types —
  `hermes_core::provider_contract` has a *different* `ProviderRequest`,
  `ProviderResponse`, `ProviderMessage`, and `ProviderUsage` shape. Mixing them
  is the single most common port defect.
- Tool results must satisfy `validate_message_transcript` (every tool message has
  a preceding call with the same id, no duplicates).
- Reach is **configuration, not a constant**: `ZION_ALLOWED_ROOTS`,
  `ZION_WRITE_ALLOWED`, `ZION_SHELL_ALLOWED`, `ZION_TOOLS_DENIED`. Defaults are
  narrow (workspace only, no writes), so anyone claiming a write or shell works
  end-to-end must show the env being set **and** the call succeeding. Three defects
  once made this a viewer that announced its own limits — `ExecShell::cmd()`
  everywhere (so `cmd.exe` on Linux), a hardcoded `write_allowed: false`
  placeholder, and a single-root jail. See
  `references/agent-capability-and-tools.md`.
- **The path jail is default-on and unconditional; the YOLO bypass is dormant.**
  `jail::resolve_in_roots()` is hard-wired at every filesystem tool call site
  (`read_file`, `write_file`, `patch`, `search`, `workspace`) — no
  `jail_enabled`/`sandbox` toggle exists in `zeon-config` or the server config,
  and `allowed_roots` only *widens* the workspace jail (empty entries are
  rejected). Mutation and shell are separately gated by `write_allowed` (default
  `false`) and `shell_allowed` — both HUD-toggled; `allowed_roots` has no HUD
  control (API-only). `PolicyConfig.bypass` in `approval_policy.rs` — the
  "bounded equivalent of YOLO / approvals.mode=off" — has no runtime wiring: no
  settings key, no route, no UI, tests only. Even bypass cannot override the
  hardline floors (root deletion, shutdown, fork bomb) or unattended denials.
  Answer "is the jail on / do we have a yolo mode" from these call sites, never
  from the blueprint: OS-level isolation (Landlock/seccomp, T3 cells) is still
  design-phase, not enforced. Re-verify wiring before relying — the bypass is
  exactly the kind of dormant surface a later feature wave may finally wire.

## Step 4 — the Harness² layer (`hermes-harness`)

Harness² is **ported into the workspace**, not merely referenced. Three pieces
carry the method, and all three are implemented and tested:

| Piece | Module | Contract |
|---|---|---|
| Eight-component tree (c1..c8) | `component.rs` | validated, diffable map; **omitted-is-inherited** edits |
| Budget ledger | `ledger.rs` | `R = 4k` rollouts, `P = 3k` sessions; identity is asserted |
| Recursion | `recursion.rs` | Propose–Probe–Compose, parallel + sequential, `ImprovementHarness` |

### Harness² coverage — the number to quote

Reference `google-research/harness2` is **12,747 lines / 38 modules**. The port is
**17,583 lines across `hermes-harness` + `hermes-bench`, with zero real `todo!()`
remaining** (the only literal `todo!()` strings left are detection markers inside
`context.rs`, which scans trees FOR them — do not "fix" those).

Every module carrying the method's logic is ported: tree + treeio, ledger,
prompts, proposer, judge, report, library, runmark, recursion, selection,
schedule, context, driver, sweep, and the JobBench / LAB / WorkBuddy adapters
with their renderers, plus the OpenCode and Codex substrates.

What is genuinely NOT done — say this plainly, never round up:

- **Benchmark datasets** (JobBench/LAB/WorkBuddy content) are downloaded from
  Hugging Face, not code. A sweep needs one materialised first.
- **No live model sweep has been run** against a real dataset. `CliProposer` and
  `CliJudge` exist; the demo uses deterministic stubs that prove wiring and the
  budget identity, not model quality.
- The Python `cli/*`, `install.py`, `preflight.py`, `demo.py` — replaced by
  `hermes harness …`.

Grep the count yourself before quoting it; it moves every wave:

```bash
wc -l crates/hermes-harness/src/*.rs crates/hermes-harness/src/prompts/*.rs \
      crates/hermes-bench/src/*.rs | tail -1
grep -rn 'todo!()' crates/*/src/*.rs crates/*/src/**/*.rs | grep -v context.rs | wc -l
```

### Proof it runs — the commands to re-run

```bash
hermes harness surface                    # editable surface + cap
hermes harness validate --dir <path>      # read a real tree off disk, validate
hermes harness demo --task smoke --k 1    # real Driver run: R=4, P=3, identity PASS
hermes harness sweep --dataset <dir> --split all --run-root <dir>
hermes discord --token-env DISCORD_BOT_TOKEN --channel <id>
```

### Production integration facts

- **Discord refuses to start with an empty `--channel` allowlist** and exits 1.
  A bot that connects, sees every message, and answers none looks like a bug, so
  the failure is loud at startup. Same for an unset token env: exit 1, and the
  token value is never echoed.
- **One runner wiring only.** `hermes_server::build_runner_from_env()` is the
  single construction path; the Discord bot and the HTTP server both use it. A
  second wiring path drifts, and a front end that behaves differently from the
  server is a bug.
- **`#![deny(clippy::unwrap_used)]` in `hermes-bench` applies to test code too.**
  Put `#[allow(clippy::unwrap_used, clippy::expect_used)]` on the `mod tests`
  block — a panic IS the assertion there, and the crate-level deny protects
  library paths.
- **`Substrate` is not dyn compatible** (`async fn` in trait). `Sweep` is generic
  over `S: Substrate`; adapter and judge stay `dyn` because they are
  `#[async_trait]`.

## Rules that must survive any change to the harness layer

- **The eight components are fixed:** system prompt, guardrails, memory, tool
  guidance, subagents, skills, scripts, plugins (`c1..c8`).
- **Always-on components share a character cap** because every token there
  competes with the agent's own output budget. Do not raise the cap to make a
  validation error go away.
- **A proposal emits only what it changes.** `ComponentTree::apply` inherits every
  unmentioned component; `diff` is its inverse. Test the round-trip.
- **The budget identity is the audit.** `R = 4k` is `k` base + `2k` candidate
  probes + `k` finals — candidate probes ARE rollouts. Getting this wrong makes
  every run fail `assert_identity`, which is the ledger working correctly.
- **Duplicate labels are checked before counts**, because a duplicate means two
  stages wrote the same run id and one silently overwrote the other: a candidate
  the ledger counts was never produced while the totals still look right.
- **The method is contrastive** — it compares behavior across executions of the
  same task and needs no ground-truth feedback. Do not add a grader requirement.

Do not re-list the ported items above as gaps; the *datasets* are Hugging Face
content, never vendored.

### Upstream Harness² facts worth re-checking, not assuming

- Apache-2.0, research code, **no releases** (initial public commit 2026-10-08).
- Python 3.12 + `uv`; it is not a dependency to vendor into the Rust workspace.
- Paper: arXiv `2610.14224`. Docs: `docs/SETUP.md`, `docs/BENCHMARKS.md`,
  `docs/EXPERIMENTS.md`.
- A local read-only clone for reference: `C:\Users\Pargon\DEV\_harness2-ref`
  (shallow). Delete it when done; do not build against it.

## Step 5 — verification gates

### The Windows workstation was reset (2026-10-26)

Branch `wip/pre-reset-20261026` holds *"backup: uncommitted work from
port/wave-integration before workstation OS reset"*. The `C:\Users\Pargon\DEV`
checkout no longer exists. The surviving source of truth is the cacheos extract at
`/home/pargon/build/f6`, promoted to `main` on 2026-10-26 (`1b41cc6`). Do not treat
the Windows path as live.

### Porting to Linux: six tests fail and none are product defects

The harness and jail logic is already correct. The tests hardcode Windows
assumptions; fix the tests, never weaken the assertion.

| Failing test | Cause | Fix |
|---|---|---|
| `judge::tests::cli_*` (3) | spawns `cmd.exe` with `/C` | `sh -c` on POSIX via a `cfg!(windows)` helper |
| `proposer::tests::cli_proposer_*` | writes a `.cmd` script, runs `cmd /C` | `sh` + `.sh` script, `chmod 755` |
| `jail::tests::*` (6) | `C:\workspace` and `sub\..\notes.txt` — a backslash is an ordinary filename char on POSIX, so the path is ONE component and traversal is never exercised | build paths with `std::path::MAIN_SEPARATOR_STR` |
| `exec_timeout_kills_a_sleeping_command` | reads `/proc/<pid>/winpid`, a **WSL-only** pseudo-file | `cat /proc/$sp/winpid 2>/dev/null || echo $sp` |

**Never "fix" these by deleting the test or relaxing it.** Each guards a real
property (verdict parsing, CLI refusal, path-escape rejection, timeout kill). The
platform-aware form asserts exactly the same thing on both hosts.

### Pushing a recovered tree without losing ancestry

Do not `git init` in the extract — that creates a disconnected history. Clone the
real repo, branch, rsync the extract over it, and commit there:

```bash
gh repo clone Vonix-Network/hermes-rust-port hrp -- --branch port/wave-integration
cd hrp && git checkout -b main
rsync -a --delete --exclude='.git/' --exclude='target/' /path/to/extract/ ./
git add -A && git commit && git push -u origin main
gh api -X PATCH repos/Vonix-Network/hermes-rust-port -f default_branch=main
```

Then **verify from the remote**, not locally: fresh-clone `main` into a temp dir and
run the gates there. A push that reports success can still omit files gitignored in
the source tree.

### Writing Rust test fixtures with the `patch` tool

`patch`/`write_file` can inject a **real** CR/LF where you meant the two-character
escape `\r\n`, producing a literal broken across lines and
`expected ';', found ...`. This bit twice in one session. Either build the block
with `concat!()` from script-produced escapes, or re-check with
`grep -c $'\r' <file>` after editing and rebuild immediately.

A port change is not done until all of these are true:

- [ ] Upstream SHA pinned and recorded, read back from `git ls-remote`
- [ ] Drift classified by ported-area impact, not just commit count
- [ ] `cargo build --workspace` passes
- [ ] `cargo test --workspace` **executed** (not just compiled) and green
- [ ] `cargo fmt --all --check` and `cargo clippy -D warnings` clean
- [ ] Provider/tool types taken from `hermes_transport::provider_wire`
- [ ] Transcript validity holds after any loop change
- [ ] README status table updated to the new truth
- [ ] Pushed, and the remote ref read back and compared to local HEAD

- **A redaction placeholder written into a request header breaks auth silently.**
  `head.push_str(&format!("Authorization: Bearer ***"))` compiles, looks deliberately
  careful, and sends three asterisks to the server — every authenticated request becomes
  a `401` that reads as a bad token. Redaction belongs in logging and `Debug`, never in
  the function that builds the wire bytes; assert on the rendered head in a test so a
  placeholder can never stand in for a credential.
- **A `Content-Length` branch must still return the bytes it already has.** A
  `take_decoded` that began `if self.remaining.is_some() || self.buffer.is_empty() {
  return Ok(None) }` refused to hand back the body it had just read, so every
  length-delimited response arrived empty while every chunked stream worked — and the
  failure presents as "the server answered nothing / the reply is not JSON at column 0",
  not as a transport bug. A known length bounds how much may be taken; it does not mean
  "wait for more". Drive one real request end to end against a socket before believing a
  hand-rolled HTTP client.
- **An IPv6 authority is split at the closing bracket, not at the last colon.**
  `[::1]:8787` has two colons; taking `rfind(':')` as the port separator and then
  guarding with "does the authority contain `]`" puts the whole `[::1]:8787` in `host`
  and defaults the port. Strip the leading `[`, find `]`, and read `:port` only from what
  follows.
- **`#[tokio::main]` plus an inner `Runtime::new()` panics.** A blocking helper that
  builds its own runtime is fine on a sync path and fatal once the caller is already
  async: "Cannot start a runtime from within a runtime". Make the handler `async` and
  `.await` the network directly; push only the genuinely blocking path (a stdin REPL) to
  `tokio::task::spawn_blocking`.
- **Prove a returned module through its real application entrypoint before counting
  the feature as delivered.** Library tests and module declarations do not show that
  a CLI command, model tool or UI action reaches it. Trace registration and caller
  wiring, exercise the actual path, and run `cargo clippy --all-targets -D warnings`.
  If shared files belong to another lane, require an exact tested hookup patch and
  an integration owner; do not rename ordinary missing wiring an owner-only blocker.
- **Parallel worktrees share `/tmp` filenames.** Several agent sessions running
  `cargo clippy … > /tmp/clippy.log` in different checkouts overwrite each other, and a
  log naming a file that does not exist in your tree is the tell. Write gate logs under
  the profile's own `cache/scratch/<lane>-logs/` directory, and resolve `readlink
  /proc/<pid>/cwd` when a process list looks like it belongs to your run but does not.
- **A short id shown as its last six characters reads as a rendering bug.**
  `stub-session` became `[ession]` in a prompt; show ids up to ~12 characters whole and
  abbreviate only longer ones.

- **A rate-limit bucket keyed on a request header is both a shared budget and a
  bypass.** `Origin` is sent by every browser and set by every other client, so keying
  on it put every tab and device behind one bucket (an ordinary session tripped a
  600/min guard) while a caller who varied the value got a fresh budget each time. Key
  on the peer address, and write the regression test as "a changed `Origin` does not
  reset the budget" — the old code passes no other test that notices.
- **A flex pane that will not scroll is a missing `min-height: 0`, not a missing
  `overflow`.** A flex item's default `min-height: auto` is its content height, so the
  pane never shrinks, overflows its parent, and is clipped by an ancestor's
  `overflow: hidden` — it advertises `overflow: auto` and still cannot scroll. Check
  every ancestor of the scroll container, not the container itself.
- **Build the executable's declaring package, then exercise that executable.**
  `cargo build -p <server-lib>` can pass without producing the runnable CLI/server:
  inspect the current `[[bin]]` declaration, build that package, hash the resulting
  binary, run its help/doctor and refusal paths, and prove its listener belongs to
  that exact binary before reporting a runnable update. Library tests are not a
  server build or a deployment gate.
- **A package declaring several `[[bin]]` targets builds tiny launcher shims first,
  and they fail until the real binary links.** `cargo build -p <pkg>` emitted three
  binaries: two ~500 KB wrappers that `exec` the third, and the ~57 MB real artifact.
  Invoking a wrapper before the third finishes linking prints
  `Failed to launch <name>. Attempts: <name> (No such file or directory (os error 2))`
  — which reads as a broken build, and a `cargo build` that returned 0 minutes earlier
  will agree with it. Read every `[[bin]]` in the manifest, identify which one is the
  real implementation and which are dispatch shims, wait for the shim's *target* to
  exist, and run `--version` on the real name. A shim that answers `--version` proves
  only that the target was found.
- **Identify every Cargo workspace root before formatting, linting or testing a
  merged Rust/Android tree.** An embedded-engine crate may declare its own
  `[workspace]`, so `cargo fmt --all` and `clippy --workspace` at the parent can
  pass without inspecting it. Run formatting, `--all-targets` strict Clippy,
  `cargo build` of the `cdylib`, and integration tests from the nested manifest;
  build the `cdylib` before a `dlopen` integration test that requires its exported
  `.so`. A successful test command with zero selected tests is not coverage.
- **Build and exercise each release surface from the same pinned candidate.** After
  Rust gates, build the package declaring the CLI binary (`cargo build --offline
  --locked -p zeon-cli --bin zeon` where that manifest still declares it), hash
  the executable and run its help/doctor/health preflight. Serve only from a
  disposable loopback home on a free port; compare the socket PID, `/proc/<pid>/exe`
  hash and `/health` response before claiming runtime proof. Build the Android APK
  with the pinned NDK and both requested ABI libraries, inspect the ZIP entries and
  signing certificate, then install only on the explicitly authorized disposable
  emulator and read back UI/process state. A debug-signed APK is not a release-signed
  artifact; successful host-Rust tests and a prior APK do not prove the new package.
- **Treat Android local-engine state as a lifecycle, not a mode label.** Test activity
  recreation after the Rust engine has initialized: a fresh per-activity client must
  not reinitialize a process-global occupied slot and strand every future turn.
  Preserve the operator's saved local-mode preference when a startup precondition is
  temporarily unavailable; never silently persist a remote fallback. Keep local
  transcript rendering across service updates, and require an explicit negative test
  before sending a provider bearer token to a non-loopback HTTP URL. Kotlin network
  security settings do not constrain a Rust HTTP client, so enforce that boundary
  in the native route itself. Check provider error codes as well as messages for
  credential material before they reach a transcript.
- **Reuse a verified dependency cache without conflating cache and tests.** An
  isolated `GRADLE_USER_HOME` may lack the already-resolved Android Gradle plugin
  while the approved toolchain's cache has it. Use the previously verified cache
  with `--offline`, keep source/build outputs isolated, then force a fresh
  `:app:testDebugUnitTest --rerun-tasks` and sum the emitted JUnit XML failures,
  errors and skips. `FROM-CACHE` is not a newly executed unit gate.
- **For JVM JNI probes, reconcile the target directory and encoding first.** A
  host probe may expect the cdylib at its crate-local `target/debug` while a
  verified build used `CARGO_TARGET_DIR`; stage the exact hashed library at that
  expected path without rewriting source, and run the probe under a UTF-8 locale
  and JDK. Verify the probe's named symbol/negative-case results, not merely its
  exit status; do not present a host JVM check as an Android-device JNI call.
- **Use one owner for an exclusive Cargo lease.** If a wrapper already takes a
  file lock before invoking Cargo, do not acquire that same lock in its parent
  runner; the child waits on the lock while the parent waits on the child. Confirm
  lock ownership and process wait state before intervening, stop only the exact
  deadlocked owned gate, correct the runner, and rerun against the same pin. Keep
  source and build output in separate scratch roots and serialize only the heavy
  Cargo commands. Never mark a multi-gate candidate green from a controller's
  exit or from a predecessor log: require every named gate's own exit and nonzero
  test-selection summary where applicable, then rehash the exact source and
  artifacts before reporting readiness.
- **Take over interrupted candidate work without duplicating writers.** When the
  owner requests direct work rather than delegation, inspect each existing worker's
  process/result state, preserve its partial edits and hashes, and repair in an
  isolated successor. Do not launch another worker or silently treat exit 130 as a
  completed candidate. Run fresh gates against the successor; if a gate exposes a
  defect, record its failure and pin again after the scoped repair. Never edit the
  source while an independent verifier is reading it.
- **A rename is two passes plus a boundary.** Ordered substitution (longest form
  first) fixes what files *say*; `git mv` deepest-first fixes what they *are called*,
  and skipping that leaves `include_str!` pointing at vanished assets. Exempt evidence
  and CHANGELOG history, let cargo regenerate `Cargo.lock`, and never restart the live
  service or move its data — that cutover needs its own authority. See
  `references/lineage-rename.md`.
- **A system-prompt update that was "supposed to happen" may never have landed; grep for its own
  vocabulary before believing it did.** A SOUL/identity file can be substantial, committed, and
  live while the specific guidance requested is simply absent — measured, an anti-slop section had
  zero occurrences of `slop` in a 212-line file that everybody believed carried it. Prove an
  instruction is present by the words only it would contain, not by the file's existence or its
  later commit date.

  Verify a prompt change at two levels, because file content and model behaviour are separate
  facts:

  1. **Structurally, from the wire.** The first turn's transcript carries the whole system
     prompt as a `system` message — fetch it and grep for each new marker
     (`curl … /api/session/transcript?id=$SID`, then assert every marker is `PRESENT`). This
     proves the embedded asset reached the model without trusting the deploy.
  2. **Behaviourally, with a probe that would fail without it.** Ask the live model a question
     whose answer shape the instruction governs and read the reply against the rule.

  Content rules that survived review: name the concrete tells rather than gesturing at
  "be concise" (empty vocabulary, significance inflation, manufactured intimacy, negative
  parallelism, rule-of-three, actorless passive, em dashes, chatbot closers); state the opposite
  failure too, because *clean prose with no voice is as obviously machine-made as prose full of
  tells*; and list what NOT to strip, since over-correcting flattens precise vocabulary and real
  detail into the same sterile register. Scope it to what the agent writes, never to copy the
  operator asked it to edit — their voice outranks the rule.

  Write the new section under the same rules it imposes. If the guidance bans em dashes, the
  section announcing the ban using them is the defect the owner will spot first.
- **A one-sentence system prompt is a product defect, not a placeholder.**
  `"You are <ProductName>, a local assistant."` gives the model no instruction to use
  the name, no awareness of the tools it actually has, and no rule against inventing
  results — so it answers exactly like a generic assistant wearing the product's name,
  and the owner reports it as "it's still set to the old name and has no tools". Move
  identity into a real file — a `SOUL.md` under the server crate's `assets/` directory,
  `include_str!`-embedded beside the other UI assets so the single binary still carries
  it — and make it state: the product name,
  the old name explicitly refused, each tool by name, the approval gate as a *decision*
  rather than an obstacle, untrusted content as data, and "never invent command output
  or results". Prove it from the wire, not the file: the first turn's `input_tokens`
  jumping to ~1.5–2k shows the prompt is being sent, and asking the live model who it
  is must return the product name. Then ask it to use a tool and assert
  `tool_calls >= 1` with `iterations >= 2` — tools being *wired* and the model knowing
  they exist are different facts, and only the second one makes them usable. Grep for
  the old identity string across **every** crate (the bot, the CLI, the server) — a
  console-only fix leaves the other surfaces claiming the retired name.
- **Separate deliberate design selection from accidental gallery controls.** Preserve
  owner-requested visual variants behind an explicit accessible settings picker;
  remove incidental swipe/digit/arrow cycling and obsolete hotbar entry points together,
  because ordinary scrolling or typing must not change the product's appearance.
  Before an additive design task, pin the existing names, indices/IDs and default;
  require baseline count plus the requested additions, not a renamed total. Render
  only the selected animation and use static picker thumbnails. After editing a
  keydown chain, run `node --check` because deleting a branch can leave a dangling
  `else`.

## Auditing for production readiness

A gap audit is a dimension-by-dimension sweep with a citation per claim, not a grep
hit count. Passing a keyword tally off as analysis is the failure the owner calls out
as "that was a very small audit": the numbers were real, the conclusions were not.

Sweep these as separate dimensions, and record what *proves* each one before writing a
recommendation:

| Dimension | What proves it |
|---|---|
| Agent loop | iteration cap, deadline, cancellation, and tool-error fed back to the model |
| Delegation | whether the spawn primitive has a **non-test caller** |
| Scheduling | a real clock driver ticking the job loop, not a config flag |
| Cost control | a price table, an accumulator, and a refusal path — token counters alone are not a budget |
| Context | compaction or trimming at a threshold, not only an iteration cap |
| Durability | journal plus recovery on boot |
| Observability | `/metrics` or a structured export, not only log lines |
| Providers | preset count, and whether adding one needs a code change |
| Tools | the real callable list, and its gaps (`edit`, `delegate`, search-vs-fetch) |

Rules that keep the audit honest:

- **`grep -c` is a lead, never a finding.** A `scheduler.rs` with a tokio driver and a
  durable run log is not "cron missing" because `/api/lifecycle` reports
  `cron_enabled: false` — that flag may mean "no loop was constructed", which is a
  config decision, not an absence. Read the caller before concluding absence, and the
  same for "sessions are in memory": an in-memory map over a journal that recovers on
  boot is not data loss.
- **Correct the audit out loud when it was wrong.** A disproved claim belongs in the
  report as a correction; dropping it silently leaves the owner with a stale finding.
  State the corrected form and credit the counter-evidence, then re-derive it — a
  reviewer's narrowing of your defect is a lead to verify, not a verdict to paste. In
  one pass a reviewer's correction was itself incomplete: it correctly established that
  a thread gets a distinct key, and checking it surfaced that the thread *classification*
  was the unreachable part. Both statements were true and only the second was load-bearing.
- **Re-verify every `file:line` citation in a design or audit document before committing
  it.** A citation is the reviewer's cheapest check, so a wrong one spends their round on
  your typo instead of your design: `sed -n '<line>p' <file>` each one and confirm it holds
  the symbol you named. A doc that wrongly cites a mechanism discredits the correct claims
  beside it, and the whole artifact is re-read rather than reviewed.
- **"Exists but nothing calls it" is the highest-value finding.** A spawn primitive
  with guard-based death reporting and capacity limits that only its own tests call is
  not a feature — it is a capability gap that every green test hides. Same shape for a
  typed error variant with no route, and an internal method with no user-visible path.
- **Do not infer a behavioural defect from an enum case the production code never
  constructs.** The mirror of "exists but nothing calls it": a `SessionType::Thread`
  variant existed, carried a `Display` arm and a round-trip test, and was never
  constructed outside them — so every claim of the form "threads get the wrong
  variant/policy here" was unreachable by construction, and the real defect was
  elsewhere. Before reporting a type-case defect, grep for construction sites and
  exclude test modules: `grep -rn 'Variant::Case' --include='*.rs' crates | grep -v test`.
  Two hits, both `Display` and a fixture, means the branch is dead and the defect you
  are describing cannot fire. The narrower claim that survives this check is the one
  worth typing, and it is usually narrower than it first appeared — a key-composition
  bug reads as "wrong session per thread" when the truth is "per-user isolation never
  engages and the reset policy is inherited from the wrong class".
- **Resolve a caller by grepping the dispatch tables, not the test tree.** A grep that
  only turns up test files has proved nothing about production wiring: the routes are
  registered as match arms in the request handler, so search the `("POST", "/api/…")`
  arms in `service.rs` and the public methods on the lifecycle/state type. A route plus
  a `pub fn` that constructs the structure is a production caller even when no test
  file names it. Get this wrong and you report a whole subsystem as unbuilt that the
  product already ships — then hand a design document to reviewers claiming the same
  absence, and they will spend a round catching your mistake instead of reviewing the
design. The narrower and usually correct claim is the one that survives that check:
  the *registration* path exists (spawn/start/stop/despawn over capacity slots) while
  the *guard-based executor* that actually runs a child turn still has no production
  caller. Two different sentences; only one is true.

When the gap is autonomy, ship the interlock before the capability: a spend ceiling is
worthless after the agent can spawn children, so order the work stop-then-workforce.

## Native tool ports and latency claims

- Distinguish a Rust tool implementation from a Rust MCP client, configuration template or Rust launcher for an external Python/Node server. Trace the actual model-callable path before claiming an integration is native or ported.
- Inventory each configured connector namespace independently and preserve its real input contract; templates and matching display names do not establish behavioral parity or credential isolation.
- Treat nanosecond-scale overhead as a target for measured in-memory lookup/dispatch, not a promise for arbitrary parsing, authorization, OS or network work. Separate those stages in optimized source-bound benchmarks and never weaken fresh authorization to improve timings.

For the contract-first port sequence, synthetic fixture coverage and benchmark measurement rules, load `references/agent-capability-and-tools.md`, sections **Native connector migration** and **Local-overhead benchmarks**.

For building, verifying, and adopting a one-file HTML export of the UI — snapshot shim, protocol-gated live mode, what an externally rebuilt bundle reintroduces, and the case of a snapshot committed as the served root page — load `references/single-file-ui-export.md`.

For writing or auditing the repo-root `install.sh` (public one-shot deploy: idempotent secrets, TLS generation, systemd unit, endpoint read-back) load `references/deployment-install-script.md`.

## Parity auditing — enumerate the full surface, never one file

When the owner asks "what is missing vs Hermes" or "are you sure you checked
everything", the first count is almost always an undercount: a single constant
(`_HERMES_CORE_TOOLS`) is not the official surface. The official toolset is spread
across `toolsets.py` (core + desktop/GUI + platform toolsets), the deferred-search
bridge (`tool_search`/`tool_describe`/`tool_call`), and the dynamic registry
(plugins/MCP servers). Enumerate every registry before reporting a number:

```bash
# 1. Tool names — every "name" schema in the tool-bearing directories
grep -rhoE '"name"\s*:\s*"[a-z_0-9]+"' tools/ tui_gateway/ plugins/ cron/ \
  hermes_platform/ agent/ | grep -oE '"[a-z_0-9]+"' | sort -u

# 2. Core list (the constant most audits stop at)
grep -n '_HERMES_CORE_TOOLS' toolsets.py

# 3. CLI surface — CommandDef names are the CLI inventory
ls hermes_cli/commands.py
grep -oE 'CommandDef\("[a-z-]+"' hermes_cli/commands.py | sort -u

# 4. Non-tool surfaces that still count as parity: plugin dirs, MCP servers,
#    skills population, cron blueprints
ls plugins/ | grep -v '\.py'
ls optional-mcps/ | wc -l
find skills optional-skills -name 'SKILL.md' | wc -l
grep -c 'blueprint' cron/blueprint_catalog.py
```

Rules for the report:

- **A set-difference over two name lists is only as good as the extraction and the collation.** Two traps cost a full rebuild of the diff table in one pass, and both report a plausible-looking wrong answer rather than an error:

  1. **The name regex will match the surrounding data structure.** Grepping a
     Python list literal with `grep -oE '"[a-z_0-9]+"'` pulled in the helper's own
     keys (`description`, `includes`, `tools`) as if they were tools. Extract only the
     list body — `python3 -c` with a regex bounded by `\[.*?\]` and `re.S`, or slice
     `sed -n '<start>,<end>p'` — and print the count before diffing; a total with three
     extra entries is the tell.
  2. **`comm` requires both inputs sorted in the *same* collation.** Sort one side with
     shell `sort`, the other from a different tool or locale, and `comm` prints
     `file 2 is not in sorted order` **and still emits rows** — so the diff looks
     computed. Generate both sides in one pass with one sorter (Python's `sorted()` on
     both sets, then set arithmetic) and drop `comm` entirely:

  ```python
  have, miss = sorted(a & b), sorted(a - b)   # a = upstream names, b = ours
  ```

  Cross-check the classification, not just the count: names that look missing but
  exist under a different name (`search_files`→`search`, `delegate_task`→`delegate`,
  a 14-tool kanban family→one board store) are **nominal** gaps, and listing them as
  missing inflates the work. Split the missing set into nominal-equivalent, real
  capability gap, one-tool-not-fourteen, and cut-because-unused — a flat "N missing"
  is not an inventory.
- **Report the enumerated total per surface (tools, CLI commands, plugins, MCP
  servers, skills), never one headline number.** The dynamic surface (MCP/plugin
  tools) is unbounded by design — full parity means the capability to host them,
  not a fixed tool count. Say that explicitly.
- **Compare behavior, not tool names.** Pin the current upstream registry and trace the port's real model-callable path, schemas, permissions, platform behavior, errors and tests. Classify narrower implementations as partial or distinct, not equivalent; dynamic plugin/MCP surfaces cannot be represented by a fixed count. In particular, compare the upstream `computer_use` driver and target session with the port's actual target and authorization before claiming Linux or Windows desktop parity.
- **Check for built-but-unwired before reporting missing.** `tool_search` was
  fully implemented with zero server references; `vision_analyze` had a handler
  but no tool registration. Grep for the name in the server's registry
  construction before listing it as never ported.
- **Write the audit into the repo** (`docs/designs/tool-parity-audit.md` and
  `docs/designs/full-parity-backlog.md` exist and are the living artifacts to
  update, not recreate) and commit it — the owner expects the audit itself to
  be pushed, not just the code.

## Owner standing rule — keep GitHub current

Every completed work item — code, docs, audits, changelogs — gets a proper commit
and is pushed to origin immediately, in the same turn. Do not batch unrelated work
into one commit; a clean message per item is what the owner means by "proper
commits". The rule applies to design/audit documents as much as to code: an audit
that is not pushed has not happened.

## Design before build on any new product line

When the owner opens a new product direction on this tree — a rename, a new base, a
scope the project has not carried before — the first deliverable is an **agreed
design, not code**. The owner's stated bar is that nothing gets thrown together to
turn out bad, and a design that two people have read is cheaper than a build they
disagree with.

1. **Write the design as a pinned artifact, not a chat message.** In-repo under
   `docs/designs/<name>/`, committed and pushed to a `design/<name>` branch off the
   current integration head — never straight to `main`. Report the commit SHA and the
   file's sha256 so a reviewer can pin exactly what they are reading.
2. **Mark owner-only decisions inline and unmistakably** — a bracketed owner tag on
   every item that is genuinely theirs (final naming, licence risk they would be
   accepting, anything destructive, public, or spending money). Everything else is
   yours to decide, and asking about it wastes their attention.
3. **Cite `file:line` for every claim about existing code**, and re-verify each
   citation with `sed -n '<line>p'` before committing (see the auditing rule above).
   A design document is read by someone whose cheapest check is your citations. Cite a
   CLI flag or subcommand in **flag form** (`--smol`, not `` `smol` ``) when a reviewer
   is expected to verify it: a claim recorded as a bare value cannot be found by
   grepping for the flag, so a true claim reads as unverified and spends a review round.
4. **Define "finished" as behavioural gates with a current measured state per gate** —
   requirement, what the code does today with evidence, and the pass condition as a
   probe that would fail on a plausible-looking port. A parity or governance document
   is never a gate; a gate is something run.
5. **Never leave a gate at "expected to pass".** That is the same unfalsifiable claim the
   gates exist to replace, one level down. If a gate is believed to need no work, run its
   cheapest evidence anyway — the crate's unit suite for the module, and one live probe
   against the running service — and record the numbers. "Expected" is a placeholder; the
   measured form (`18 passed, 0 failed`; live route returns `total: 62, dropped: 0,
   skipped: []`) is the deliverable. If only part is measurable, split the gate into what
   is measured and the one outstanding end-to-end step, rather than marking the whole gate
   green.
6. **Pin a letter per gate and keep the mapping in one table.** Steps named A/B/C/D and
   gates named 1–4 drift apart after the first revision, and a reviewer cannot tell which
   change closes which gate. One table — letter, gate, one-line work — and every gate
   either has a letter or is explicitly "no build". When a reviewer asks where a gate
   sits, the answer should be a row, not a paragraph.
7. **A "no new verb needed" pushback usually resolves to exposing an existing mechanism.**
   When a reviewer asks whether an existing action already covers a gap, check two things
   separately: whether the surface accepts the parameter (e.g. a write path that sets the
   record id to `None` and derives it), and whether the *store* already has the correct
   primitive (a `supersede`/`archive`/`replace` method). A derived-id invariant that
   prevents caller-chosen ids is a security property to preserve, not an oversight — so
   the fix is to expose the existing primitive as an approval-gated proposal, never to
   widen the derived-id surface to make the gate easier.
8. **No renames under a working label.** A floated product name is a label over the
   live runtime identifiers: crates, the binary, env prefixes and the state directory
   are load-bearing for running services and move only with an alias policy. Say this
   in the design so a later session does not helpfully find-and-replace.
9. **Do not build past an unreviewed design.** When a peer lane is reviewing the
   design, stop at the artifact and report. Starting the implementation converts
   their review into a diff review, which is the expense the design step exists to avoid.
10. **Supersede a design version by adding the new file, not by rewriting the old one.**
    Keep `DESIGN.md` as the live head and copy the prior revision to a versioned name
    (`DESIGN-v<N>.md`) with its original digest intact, then note the supersede in a
    revision table at the top of the head. A reviewer who read v<N> needs to see exactly
    what they read, and an overwritten file destroys that. Report the head's sha256 and
    the retained revision's unchanged sha256 so both are pinnable.
    `write_file` refuses to overwrite a file it has not read in full this session — read
    every page first, or the write is blocked (and re-emitted stale content is worse than
    the block). After inserting a section, re-grep the `^## ` / `^### ` headers: an edit
    that replaces a neighbour's heading silently renumbers the document, and a section
    can land before the one it should follow.
11. **When ownership of one layer moves to another lane, add an ownership section and mark
    the affected rows provisional — do not delete your analysis.** Name the layer, name
    the owner, list the specific rows in the document that touch it with their status
    (`provisional`), and state what did *not* change (gates, inventory, build order).
    Deleting the rows loses information the other lane needs; leaving them unflagged
    presents your provisional call as a settled decision they inherited.
12. **Baseline the safety net before a rewrite, and record the number, not just the
    result.** An overhaul cannot be accepted against a suite that is already failing,
    because its regressions are indistinguishable from what shipped. Run the project's
    own suites **before touching anything**, twice, and record
    `pass/flaked/failed/total` plus the failed names — twice separates deterministic
    breakage from load flake, and a runner may already report both columns. A
    pre-existing hard exception in live code belongs in the baseline count, not in
    prose; it is the reason the baseline is not green. Then make Tier 0 explicit: fix
    each failure, or quarantine it **by name in a written list**, before the first
    rewrite commit. Quarantine is acceptable; a silent skip is not, because it deletes
    the denominator that makes "did the rewrite break anything" answerable at all.
13. **A numbered review that arrives with a part missing is not a complete review — say
    so, and do not infer the absent part.** Peer review arrives as `(1/3) (2/3) (3/3)`,
    and delivery can reorder or drop a part, especially when a send is retried: the
    content lands unlabeled, or after the parts that were meant to follow it. The visible
    parts reading as complete is exactly the trap, because the missing part may carry the
    only finding. Record which parts you hold, ask for the gap by number, and hold the
    design gate at "pending reconciliation" rather than absorbing silence as approval.
    When the missing part is re-sent and turns out to be a labelling artefact rather than
    a lost finding, say that too — "verified, nothing further to fold in" closes the loop
    the same way a new finding would, and an unconfirmed gap left open either blocks work
    that is ready or gets quietly forgotten.

## Desktop implementation and preview workflow

1. Inspect the actual desktop entrypoint, toolkit and live build state before choosing
   a packaging strategy. Treat a mapped shell, a working agent client and a signed
   installer as separate deliverables; an entry field with a disconnected Send handler
   is not an agent integration.
2. For this user's product desktop, prefer a Tauri host reusing the operational web UI
   and existing Rust engine over maintaining a visually separate GTK interface.
   Keep visual UI/orb ownership separate from native lifecycle/packaging ownership.
   Do not promise low latency from the framework choice; measure real startup, idle
   resources and interaction responsiveness on target platforms.
3. Keep previews headless by default. When the owner explicitly requests a desktop
   window, use the live display and an isolated preview profile, not their real agent
   home. Launching a preview is not installing or publishing a release.
4. Check native build inputs and observation tools before launching. Persist the exact
   executable, PID, profile and launch phase immediately after spawn; a verifier-tool
   failure must not leave a live app mislabeled as still building. Recover verification
   against that owned process instead of blindly launching another instance.
5. Verify a visible nonzero-sized window belongs to the exact launched executable/PID,
   not merely to a matching title. Report a connection launcher as a launcher until the
   real authenticated engine/console path is exercised. Preserve unrelated windows and
   leave the requested preview open; remove only owned disposable test profiles.
6. Before release claims, run target-platform packaging, lifecycle, native-bridge negative
   tests, real engine smoke tests and independent candidate review. Rebuild embedded UI
   assets after edits; screenshots must bind to the source and binary actually served.
7. For synthetic GTK user-path QA, run the **normal** window rather than a header/footer-only mapping probe. Bind a private display, HOME, XDG_RUNTIME_DIR and session bus before launching accessibility services; read back the AT-SPI bus address and require it to resolve inside the test root, because a private display alone can still activate a bus socket under the owner's runtime. Drive a loopback fixture through token entry, duplicate-name session selection by ID, Send, streamed transcript and offline refusal; match the fixture's actual requests with widget/read-back evidence. Stop only owned test processes and disclose any runtime-directory touch instead of reporting zero effects.
8. **Measure a surface's delivery before writing a rule scoped to "native" or "web".**
   A layer's own framing is not evidence: a product can be "no website, no Electron, no
   webview" and still serve its main console as HTML over HTTP. Confirm with one live
   probe — request the surface, read `content_type` and the first bytes — and classify
   each surface separately (native widget toolkit vs. served document). The consequence
   is mechanical: a rule that must hold on both surfaces cannot be written once, because
   the mechanisms differ (a CSS `@media (prefers-reduced-motion)` query versus
   `GtkSettings` plus render-loop enforcement). State the rule per mechanism, or the
   surface written second silently does not have it.

For the tested Tauri build, engine smoke test, icon input and X11 window-verification
recipe, load `references/desktop-build-and-preview.md`.

## Porting a Python safety layer (gate, scrubber, validator)

Deterministic safety code is where "it compiles and the suite is green" most
reliably lies. Four rules that are not visible from the code:

- **A ported module that is not called from the real entry point is not ported.**
  Prove each behaviour by driving a real turn against a loopback mock provider and
  asserting on the observed output — and assert the NEGATIVE paths cost nothing (an
  off-scope request and an injected directive must reach the provider zero times,
  counted in the mock).
- **Never advance to the next task while a known gap exists.** Benchmarking or
  deploying a component whose safety layer you know is incomplete measures the wrong
  artifact. State the gap as a number in readiness output (`14 of 18 tools need the
  backend`) so "done" is checkable rather than asserted.
- **A redaction test is the easiest test to make vacuous.** Assert on the exact value
  fed in, and add a negative control: stub the redactor to return its input, require
  exactly the redaction assertions to go red. A guard never shown to fire is
  indistinguishable from one that cannot fire.
- **When a source read shows `***` where you expected a literal, do not "fix" it.**
  A redaction layer between you and the file misleads the repair; verify by execution
  or raw bytes first. Build credential-shaped fixtures from concatenated parts so no
  literal key exists in source.

For the regex translation table (look-around, backreferences, the raw-string
line-continuation trap, `\"` terminating `r"..."`), the check-ORDER rules that
invert a security decision, the fixture patterns above, **and §7–8 on deriving helper
parity by running the original rather than reading it**, load
`references/porting-python-safety-layers.md`.

## Pitfalls

- **A test fixture keyed on `process::id()` alone is shared between parallel
  tests.** Two tests in one binary share the pid, so whichever finishes first
  deletes the temp directory out from under the other and the survivor fails with
  `write: Os { code: 2, kind: NotFound }` on a fixture it just created. Add a
  per-call counter to the path
  (`format!("{}-{}", process::id(), SEQ.fetch_add(1, Ordering::SeqCst))`). If the
  fixture feeds a long-lived `Arc`, do not delete the directory at the end — the
  asset is already loaded and the cleanup is a race, not hygiene.
- **A readiness command that has never been shown to fail is decoration.** Same
  discipline as a negative control: run `check`-style commands against a
  deliberately broken config and require a non-zero exit AND the named blocker in
  stdout. A gate that only ever runs against a good config proves the command
  executes, not that it gates.
- **A builder with a dozen positional arguments swaps silently.** Half the
  arguments are the same type (`u64` token counts next to a `usize` reply length,
  two `&str`s adjacent), so a transposed call compiles and records the wrong field
  forever. Take a struct with named fields and let clippy's
  `too_many_arguments` (7) be the tripwire rather than an `#[allow]`.
- **A single-slot cache answers every caller with whichever value it saw FIRST.**
  A cache holding `Option<T>` instead of a map keyed by a content hash silently
  returns the first caller's value to everyone after it. Harmless while one
  process has one input — until a reload or a second caller exists, and then the
  wrong data is used with no error. Key the cache by a hash of the input.
- **A skill or reference that points at a file which does not exist is worse than no
  pointer.** `skill_view` returns the SKILL.md happily and the missing depth silently
  never loads, so an agent believes it has the procedure. Before adding a
  `references/<topic>.md` link, confirm the file exists or write it in the same call;
  when you name another skill's reference, name the skill and the topic instead of a
  path, so a rename cannot dangle the pointer.
- **A crate-level `deny(clippy::unwrap_used / expect_used / panic)` also applies to
  `mod tests`.** A panic IS the assertion there, so put
  `#[allow(clippy::unwrap_used, clippy::expect_used, clippy::panic)]` on each test
  module rather than weakening the crate lint — the deny is what protects library
  paths. Do the same in `hermes-bench`.
- **Fix `expect()` in library code by making the path total, not by allowing it.**
  Where a lookup provably cannot fail (an entry inserted one line above), return a
  typed error with an `unreachable` comment instead of `expect()`. It reads the
  same, keeps the lint on, and means a future refactor that breaks the invariant
  produces an error rather than a panic in production.
- **`#![deny(missing_docs)]` is not this repo's convention** — adding it to a new
  crate fails on every public field. Match the neighbouring crates' lint policy
  instead of importing one from another project.
- **A `query_param`-style helper may expect the whole path-and-query.** One that
  splits on `?` returns `None` when handed only `uri().query()`, so a parameter
  silently never parses and the route reports it as missing. Read the helper
  before calling it, and assert the parameter actually arrives.
- **`std::io::Error::new(ErrorKind::Other, ..)` is deprecated in favour of
  `io::Error::other(..)`** under current clippy; the old form fails `-D warnings`.
- **On Windows with Smart App Control on, `cargo test` can be blocked**
  (`os error 4551`). Build/typecheck/lint still work; a fresh target dir under
  the main repo often executes where the worktree path does not. Record which
  target dir produced the evidence. See the port's `docs/HOST-CONSTRAINTS.md`.
- **Do not trust a worker's `candidate_complete`.** Re-run the gates yourself on
  a frozen candidate; a worker may have built into a different target dir.
  The specific shapes where a report and the repository disagree — unwired
  module, second `[workspace]` root, tests that only pass in isolation, the gate
  that was never run — are in `references/worker-output-failure-modes.md`.
- **Run all four gates before the commit, not after.** `cargo build` and
  `cargo test` both pass while `clippy -D warnings` fails; shipping then means
  pushing a red gate and correcting it in the next commit.
- **`cargo build` never compiles test targets, so it cannot report a test module you
  broke.** Changing a function signature or adding a struct field leaves `cargo build -p
  <crate>` green while every call site in `mod tests` is still broken; the tell is a
  build that finishes in well under a second on files you just edited, because nothing
  was recompiled. Gate with `cargo check -p <crate> --all-targets` (which reaches test
  modules, examples and integration tests) and `touch` the edited files first when the
  previous build's fingerprints look stale. A lib-only green is not the crate's gate.
- **`encode` runs serde over its argument.** Returning an already-serialised
  document through an `encode<T: Serialize>` helper wraps it in a JSON *string*, so
  the client receives a quoted blob instead of the object. Write pre-serialised
  bodies with the raw-bytes helper.
- **A file-listing endpoint must not take its root from the request.** Resolve the
  configured root once at startup, canonicalise it (which removes `..`), store it on
  the app state, and let no query parameter, body field or path segment reach it —
  traversal is then absent by construction rather than filtered. Unset must mean
  *disabled, with a clear 404*, never "index the process cwd": a cwd fallback
  silently discloses whichever directory the service happened to start in. Inside
  the walk, skip symlinks entirely (no escape, no loops) and deny credential-bearing
  names (`.env`, `id_rsa`, `credentials`, `.netrc`, `.pgpass`, plus `.ssh`/`.aws`
  trees) — an endpoint that discloses filenames must not disclose secrets. Test the
  refusal paths, not just the happy one.
- **Confirm which process owns the port before believing a response.** After a
  rebuild the previous binary can still hold the listener, so a probe answers from
  the old build and "verifies" a fix that is not running. Resolve the listening PID
  from the socket table, stop it, wait until the port reports free, then start the
  new binary. Equally, grep the *served* bytes for a marker unique to the change — a
  200 says nothing about which revision answered.
- **A 200 on the port is not evidence your server started.** A host running several
  services will already have the port you assumed free, and that unrelated program
  answers health and root probes convincingly — a Jarvis/dashboard process answering
  on the port a freshly launched candidate intended to use reads as a successful
  start. Check `ss -ltnp` for the PID *and its command line* before probing, confirm
  the PID is the one you launched, and read your own process log for the
  `listening` line. When the command that answered is not yours, the launch failed
  and the probes measured someone else's product; pick a free port and re-verify
  from a log line rather than from an HTTP status.
- **Read the config loader before writing a config file.** A path named like a TOML
  file is not evidence the loader parses TOML: `ZionConfig::load` deserialises with
  `serde_yaml`, so a `serve.toml` fails with `invalid type: string, expected struct`
  — and the error quotes your whole file as one string, which reads like a malformed
  scalar rather than a format mismatch. Grep the loader for `from_str` to see which
  parser it uses, and prefer the documented environment overrides
  (`ZION_BIND`, `ZION_HOME`, `ZION_AUTH_MODE`, `ZION_AUTH_TOKEN_ENV`) so the config
  format is never in question.
- **A non-loopback bind refuses to start without auth, by design.** The server exits
  with `refusing to bind <addr> without authentication` unless
  `ZION_AUTH_MODE=required` and `ZION_AUTH_TOKEN_ENV` names a variable holding a
  token. That guard is correct — do not weaken it to make a LAN preview work; set
  the mode and a generated token instead. Note the two auth surfaces are separate:
  the bearer token legalises the bind, while the browser owner session (claimable
  on first visit) is what a human signs in with.
- **Moving a route leaves dead includes, aliases and tests behind.** Repointing the
  root to a different page is not done at the match arm alone: delete the retired
  path's `include_str!` constant so nothing dead compiles in, drop any transitional
  alias, and invert the tests — a test asserting a retired route still returns 200
  is actively holding the old behaviour in place. Assert the new intent instead
  (root carries the expected marker, retired paths are 404). Grep the test tree for
  each removed path before claiming the change complete.
- **A required gate with zero selected tests has not exercised its target.** Inspect exact names/filters and actual suite summaries before reporting a pass; a successful wrapper or empty count filter is insufficient. Distinguish legitimate empty doc-test suites from a required browser/runtime regression that was accidentally filtered out. When merging a new enum variant used by more than one desktop renderer, search every exhaustive `match` and compile both feature modes. Keep the fixture's list order distinct from its click-script order, and assert against the actual diagnostic format rather than an assumed substring; otherwise a correct product branch can still ship with a red or vacuous test.
- **Choose the effective UID and namespace per test's contract.** Permission-failure tests based on mode bits must run without root privileges; a root-mapped user namespace can make an intentionally unwritable fixture writable. Run those and compatible browser tests as the normal user, and isolate display/filesystem fixtures separately where needed. Record `id -u`, relevant fixture variables and inner test exits; do not weaken assertions or call a namespace wrapper's exit zero a passing suite.
- **An un-fetched upstream clone reports a stale remote head.** `git ls-remote`
  hits the network and disagrees with a stale `origin/main` after a `fetch`.
- **A big drift number is not a work estimate.** Classify first.
- **Never edit the old pin in place.** Create a successor pin; the prior pin is
  the history that makes the change auditable.
- **`rust-toolchain.toml` must stay host-neutral** (`channel = "1.99.1"`, not a
  full target triple) so the same checkout builds on Windows and Linux; use
  `rustup override set` for per-host differences.
- **A `tokio::sync::Mutex` held across a provider call makes every reader wait for the
  whole turn.** A detached turn that takes the session's transcript lock and then awaits
  `run_turn(...)` keeps the guard live for every provider round-trip inside that future,
  so a read endpoint that awaits the same mutex (`/api/session/transcript`, what a browser
  asks for on refresh) blocks until the turn ends. A slow provider turns "refresh the page"
  into a multi-minute hang; a stalled one makes the session look permanently unrecoverable.
  Run the turn on an owned snapshot instead: lock, `clone`, drop, await, then re-lock only
  to write back. A turn is the sole writer for its session, so the read-modify-write cannot
  race, and a reader sees the transcript either before or after the turn, never mid-apply.
  The smell that this rule was already known: a sibling field carried the comment *"a plain
  `std` mutex, never held across an await: metadata reads must not queue behind a provider
  call"* while the transcript field next to it did exactly that. Audit every async mutex in
  a request path for a guard spanning an `.await`, and prefer an `AtomicBool` plus a
  `Drop` guard for cheap per-session status flags — a status read must never be able to
  block on the work it reports.
- **Never build a second tokio runtime inside an async context.** A synchronous
  `Driver::run`-style entry point that calls `Runtime::new()` + `block_on` panics
  with "Cannot start a runtime from within a runtime" when the caller is already
  async (`#[tokio::main]` CLI, the server, a `#[tokio::test]`). Two fixes, both
  needed: reuse an ambient `Handle::try_current()` and only build an owned
  runtime when none exists; and have the async caller run the sync function via
  `tokio::task::spawn_blocking` so it is off the async context entirely.
  `Handle::block_on` inside an async task is NOT a workaround — it panics too.
- **Verify the CLI actually runs, not just compiles.** `cargo build` success says
  nothing about a runtime panic on the real path. Run each subcommand against a
  real argument set and check the exit code, including the refusal paths
  (missing allowlist, unset env var) — those must exit non-zero for systemd to
  treat them as failures rather than silent restarts.
- **Never read the exit code through a pipe.** `cmd 2>&1 | tail -5; echo $?` reports
  the *last element of the pipeline*, so `tail`'s success becomes the command's
  verdict and a refusal path reads as `EXIT=0`. This silently inverts the one check
  the bullet above exists for: a no-backend refusal that correctly exited 1 was
  recorded as a pass until it was re-run as `cmd >out 2>err; echo $?`. Redirect to
  files or use `PIPESTATUS[0]`, and prefer the un-piped form whenever the exit code
  is the evidence.
- **Prove streaming/reconnect behaviour against the real binary, not the types.**
  A green unit suite says nothing about the seam between the runtime and the
  transport, where the real defects live: replay queued from inside a spawned task
  (empty first poll), recovery that updates durable state but never emits it, and a
  typed error code that is defined but never delivered. See
  `references/streaming-runtime-verification.md` for the probe shape, those three
  failure modes, how to make a probe's mid-flight precondition true (synthetic
  loopback provider, and why it still needs a placeholder API key), how to invert
  a probe that was written to document a defect once that defect is fixed, and the
  lint policy for a new crate with `deny(unwrap_used)`.
- **`kill -9` is the only honest crash-recovery test.** A graceful shutdown can
  flush state the crash path would lose.
- **A stray `~/.zion` directory in the cwd is a real defect, not test litter.**
  A `default_home()` that falls back to the literal `"~/.zion"` string does no
  tilde expansion, so any default-config construction creates a directory named
  `~` in the working tree. It reappears after every test run; clean it before
  counting identity paths, and report it rather than silently deleting it. Also
  exclude it when snapshotting or pinning a candidate: a snapshot taken with that
  directory present carries account/device/session JSON into every successor and
  worker copy. Build the file manifest from an explicit exclude (`crates/*/~/**`,
  `target`, `build`, `.gradle`), assert no `~` path component in the pin, and follow
  `security-audit-workflow` ("Unexpected account/session material") before
  continuing.
- **`ZionConfig::default()` resolves home from `ZION_HOME`, so a test that uses it
  writes into the operator's real profile.** Once the runtime journals sessions
  durably, a suite built on default configs records them under `~/.zion` and later
  tests then read earlier tests' sessions back — which presents as order-dependent
  or cross-contaminated assertions, not as a leak. Give every test a unique temp
  home and prove the isolation by running the crate suite and confirming `~/.zion`
  is still absent afterwards, rather than trusting that the fixtures look isolated.
- **A test-only env key must not look like a documented config alias.**
  `scripts/check_docs.py` counts any literal `ZEON_*` string in the source as a
  claimed alias that needs a documented source read, so a crash fixture's
  `const KEY: &str = "ZEON_CRASH_FIXTURE_PATH"` fails the docs self-test even though
  it is a parent/child handoff, not configuration. Build it as
  `concat!("ZEON", "_CRASH_FIXTURE_PATH")` so the full literal never appears, and
  expect `scripts/test_check_docs.py` at 16/16 — every new fixture key reintroduces
  this failure, and it reads as a docs defect rather than a test defect.
- **The docs self-test goes stale once real code reads the alias.** Its "claimed
  `ZEON_*` with no source read" fixture mutates README and expects a failure; when a
  module genuinely reads `ZEON_*` the claim is legitimate, the checker is right to
  pass it, and the fixture reports 15/16 as if the checker regressed. Fix the fixture
  (strip the `"ZEON_` literals from its snapshot), never the check.
- **Adding a route changes the documented count.** `check_docs.py` fails on README and
  CHANGELOG until the routed-pair total matches `service.rs`; update both in the same
  commit as the route — including the per-table subtotal the README quotes (a new arm in
  `console_route` changes `82` as well as the total).
- **Audit the counter before trusting a green `check_docs.py`.** A counter that matches
  every `("GET", "/path")` tuple in `service.rs` instead of only dispatch match arms
  reports a number that contradicts the code (140 where the dispatch tables hold 121).
  Count with a stated method — the three dispatch tables, or-groups counted per
  alternative — compare against your own count, and correct whichever side is wrong;
  never relax the check to make the doc pass. A self-test whose `mutate()` anchor is the
  number under test then raises `AssertionError: mutation anchor not found` rather than
  failing the check, so fix the anchor whenever the count changes.
- **Doc-stated defaults drift from the source constants.** `docs/VOICE.md` quoted
  `playai-tts` and `Fritz-PlayAI` while `voice.rs` held
  `canopylabs/orpheus-v1-english` and `hannah`. Read the `pub const` values, not the doc,
  and expect the checker to grow a `voice_defaults`-style gate.
- **An `Option` state path is memory-only and silent.** `AuthStore::open(None)` puts the
  account and every session in a `HashMap`, so a restart unclaims the deployment and
  signs the owner out with no error. Resolve a default under the deployment's own home
  and test that a store exists with zero configuration.
- **Derive a sidecar path once, for read and write alike.** Writing `sessions.json`
  while opening it via the *account* path finds nothing and behaves exactly as before;
  an `Option` loader makes "wrong path" and "nothing saved" indistinguishable, so only
  a reopen test catches it. A green write is not a green read.
- **Changing a resolver's default changes test isolation.** Once it stops returning
  `None`, tests that relied on "unset means memory-only" share real state and collide
  (409s, order dependence) in a suite you did not touch. Thread the deployment's own
  home in, not a process-global default, and re-run the whole crate.
- **Process env needs one lock shared across modules.** An `ENV_LOCK` private to one
  `mod tests` cannot serialise another; the symptom is random assertion failures, not a
  lock error. Put it in `#[cfg(test)] pub(crate) mod test_env`.
- **A config report and its writers must agree on precedence.** Reporting
  `from_env: true` while the save path overwrites that variable tells the operator
  something false. Decide one rule, apply it on load *and* save, and pin it with a test
  that reopens the store — else a restart reverts the owner's last action.
- **Plain http on a LAN is not a secure context, so the browser withholds the mic.**
  `navigator.mediaDevices` is *undefined*, not denied, so a check on
  `window.SpeechRecognition` alone reports "ready" while every press does nothing.
  Serve TLS or browse from `localhost`; see
  `references/console-auth-and-voice.md` for the two-origin measurement, the TLS env
  contract and the credential-store contract.
- **A capture-phase `stopImmediatePropagation` kills a bubble-phase shortcut.** The key
  does nothing with no error because the event never reaches the other listener; bind
  the real action there or drop the swallow, and never let a demo handler stand in for
  the real effect.
- **Check `Cargo.lock` before ruling a design out as "needs a crate".** `rustls` and
  `tokio-rustls` were already transitive, so native TLS built `--offline`.
- **Name an account surface by what it does.** A page that claims an unclaimed
  deployment is `/setup`, not `/register`; keep the old path as an alias so bookmarks
  do not 404, and state why setup is closed rather than rendering a doomed form.
- **Verify claim flows only in an isolated disposable profile.** First-run setup creates durable account state, so never exercise it against the owner's deployment or wipe the owner's `account.json`, `sessions.json`, or `credentials.json` to undo a test. Use a separate home and port, verify its setup and cleanup, and preserve existing live account and session data.
- **Never probe against the port the owner is using.** Restarting the live instance to
  put a new binary behind a browser test drops the owner's session and, with a wiped
  home, unclaims the deployment — twice in one session in this shape, and each time it
  presented to the owner as a product bug rather than a test artefact. Bring the
  candidate up on a **second port with its own copy of the deployment home** (copy the
  TLS pair and nothing else), claim *that* throwaway instance, run the browser probe
  against it, and leave the owner's port and files untouched. Verify afterwards by
  listing the live home's files and confirming `credentials.json` still holds the
  owner's saved settings.
- **Probe the rendered page, not the endpoint, for anything a panel draws.** A
  settings section that throws before painting disappears with no visible error
  while every route it calls answers 200: the call was to a method that does not
  exist on the API object (`Api.api.get('/x')` on an object exposing only named
  calls), so the promise rejected and the section never mounted. Drive the real page
  in a browser, open the panel, and assert the DOM nodes exist — a green route test
  and a green JSON response together still miss this. When adding a *new* control to
  an existing pane, assert its specific nodes (`select.cred-select`, option count,
  the saved value selected) rather than a generic "pane rendered" check; the pane
  rendering correctly is exactly what shipped alongside the section that vanished.
- **A control that saves a value must be able to demonstrate it.** A "Test" button
  that fires the real route and then throws the response away tests nothing the
  operator can perceive — for audio it must decode and *play* the bytes, and for
  anything else it must show the value the server will actually use. Fetch-and-discard
  passes every automated check and leaves the user unable to tell success from
  silence.
- **Keep configuration out of the secrets list.** Listing the engine and URL names
  alongside API keys makes each field render twice — once in the key section and
  once in the settings section that actually owns it. Separate config from secrets in
  the API response, not just in the CSS.
- **Speech, tools and identity each have a reference — read the right one before
  touching that surface.** `references/console-auth-and-voice.md` (mic secure
  context, TLS, credentials, sessions, account pages),
  `references/voice-engines-and-tts-providers.md` (pipeline timing, Groq's Orpheus
  wav-only/six-voice/daily-token limits, silent-fallback diagnosis, push-to-talk,
  local whisper), `references/agent-capability-and-tools.md` (reach config, the
  multi-root jail, adding a tool without breaking the count, `search`/`web_fetch`).
- **Never assert a capability limit in identity text from assumption.** Writing "it
  does not open network sockets" into `SOUL.md` made the model repeat it back as its
  own limit while `curl` worked fine — the operator reads that as a crippled product.
  Measure first (one real call), then write the limit or write nothing, and add the
  anti-hunch rule: try it and report what happened.
- **`-f` patterns match the shell running them, so `pkill -f` and `pgrep -f` both lie.**
  `pkill -f <pattern>` kills its own command line, so the following `rm`/restart never
  runs and the command exits on signal 15; match the binary path only and clean up in a
  separate call. A readiness loop running `pgrep -f '<cmd>'` matches **its own bash
  line** and reports the build running forever — seen twice in one session, once after
  the binary had linked. Never gate on a `-f` pattern you are also typing: use
  `ps -eo pid,comm`, read the artifact mtime, or re-run the command and take its exit code.
- **The same self-match on the READ side makes `pgrep -f` report a build that already
  finished.** A loop polling `pgrep -f 'cargo build --workspace'` matches the bash
  wrapper whose own command line contains that literal, so it answers "still building"
  indefinitely and you report a completed build as running. Read the real signal
  instead: `ps -C rustc` (no `rustc` means no compile in flight), the artifact's mtime,
  or cargo's own exit code from an explicit `cargo build --workspace; echo EXIT=$?`.
  Prefer re-running the bounded build and reading its exit status over polling for a
  process at all — an idempotent `cargo build` on a finished tree returns in under a
  second and states the truth once.
- **An exported `ZION_WORKSPACE` silently poisons the server test fixtures.** With it
  set, every front end resolves a *durable* account at `<workspace>/.venix/account.json`;
  running any CLI probe then leaves an owner record behind, and `/api/auth/setup`
  answers `409 already_claimed` for the rest of the session. The symptom is 12 of 14
  `device_auth_tests` failing while each one passes when run alone, with
  `Option::unwrap()` on `None` at `setup.cookie` — it reads exactly like a code
  regression and cost ~40 minutes to trace. Export `ZION_*` only inline for the single
  command that needs it, never for the shell, and `rm -rf .venix` before trusting a
  suite. Confirm recovery by re-running the module with
  `env -u ZION_WORKSPACE -u ZION_API_KEY -u ZION_ACCOUNT_FILE -u ZION_DEVICES_FILE`.
- **A deny-path test that runs against a real or unreachable endpoint proves the fast
  path skipped the network — but only if you make the network answer impossible.** Build
  the fixture on `http://127.0.0.1:9` (the discard port): any request fails immediately
  instead of hanging, so a permission check that answers correctly under it demonstrably
  answered from configuration. Assert the *denial* on the REST-failure branch separately
  (`Err` → deny), because admitting on transport failure turns an outage into a security
  hole and no happy-path test notices.
- **A non-success HTTP status formatted into a `String` cannot be branched on later.**
  An `execute()` helper that returns `Err(Http(format!("HTTP {status}: {body}")))` forces
  every caller to match prose, so a 403 becomes indistinguishable from a transport fault
  and gets retried forever. Add a typed variant carrying `status`, and keep the formatted
  form only for display. Test the branch that consumes it — the 403/404 arm — not just
  the 200 path. One pre-existing `dead_code` error elsewhere aborts the run and prints
  only that crate's error, which makes "clippy is red" and "my code is unproven" the
  same output. Add `--no-deps` and name your crates
  (`-p a -p b --all-targets --no-deps -- -D warnings`) to lint only what you touched,
  and prove the remaining failure is identical at the base commit by running the same
  command in a detached worktree of it.
- **`--all-targets` reaches examples and integration tests, which a lib error hides.**
  `crates/*/examples/*.rs` and `tests/*.rs` can lag a struct change and fail to compile
  for months because the lib failure aborts the build before they are attempted — one
  documented command in `docs/MEMORY-FOOTPRINT.md` could not build at all. Missing
  fields on a struct literal are the usual shape; fix them with the value that
  preserves current behaviour and say which field was absent and why.
- **Adding a field to a config struct is a sweep, not a single edit.** Compilation
  reports `E0063` for **one** literal at a time, so fixing the first site and rebuilding
  buys a fresh build cycle per site — and a scripted follow-up that inserts the field
  after every `old_field: …` line will double-insert into the site you already patched
  by hand, which fails as `E0062 field specified more than once`. Before building,
  enumerate every hand-built literal and fix them together:

  ```bash
  grep -rn 'VoiceConfig {' --include=*.rs crates/ | grep -v 'pub struct'
  ```

  A literal using `..Default::default()` or `..Other::preset()` needs nothing and must
  be left alone — that spread is what makes it immune to new fields, so prefer adding
  fields with a `Default`-carrying preset rather than another required one.

  Do the same for every type the change touched, not just the one that failed: the
  compiler names sites in the order it reaches them, so the first `E0063` is not the
  count. Count the literals before the first build, not after the third.

  Sweep by brace-matched literal, never by "the line before the closing brace": a
  naive script that anchors on the last field inserts into **constructor calls** too.
  `ServerRuntimeConfig::from_env()` matched a `ServerRuntimeConfig {` pattern, the
  matcher treated the following function body as the literal, and fields were injected
  into ordinary code — `expected ';', found 'route_name'`. Detect the literal by
  matching `Type {` and walking braces, or enumerate the `grep` list and patch by hand;
  a call site has no field list to extend.

  The same sweep applies to a changed **function signature**: `grep -rn 'fn_name('`
  across the whole repo — sibling crates and integration tests (`tests/*.rs`) call the
  helper too, and `E0061` reports one broken call site per rebuild cycle. And when a
  suite fails after a change, prove pre-existing before blaming yourself:
  `git stash && cargo test … && git stash pop` — a failure that reproduces on the
  clean base is not your change, and the stash proof is the evidence to quote.
- **A tool-call id must be unique across the whole transcript, not per turn.** A
  scripted test provider that answers every turn with `"call-1"` fails
  `validate_message_transcript` with "duplicate tool call id" on the *second* turn — a
  genuine wire rule, since call/result matching is by id. Derive ids from a counter in
  fixtures, and treat that error as the validator working rather than a fixture bug.
- **A native window is proven by `realized && mapped && size > 0`, not by a toolkit
  returning success.** `gtk4-broadwayd :N` gives a real GTK4 backend with no X server
  and no Wayland compositor, so a window can be proven on a headless box without ever
  appearing on the operator's screen. Two traps: the daemon creates
  `broadway<N+1>.socket` (an off-by-one — glob the runtime directory for
  `broadway*.socket` and use what is there, never compute the name), and `XDG_RUNTIME_DIR` must exist before launch or it exits
  claiming it cannot bind the address, which reads as a display failure. Gate the
  shell behind an optional feature with `required-features` on its binary so a host
  without GTK still builds the workspace.
- **A webview dependency being absent does not make a desktop shell impossible.**
  Check the actual toolkit before accepting "no desktop UI": `webkit2gtk-4.1` and
  `-4.0` can both be missing while `gtk4` is installed with dev files. A native window
  also removes the HTML/JS attack surface a webview adds.
- **`clippy::await_holding_lock` fires on a test that awaits while holding the env
  mutex.** A new `#[tokio::test]` that calls `crate::test_env::lock()` and then awaits
  fails `-D warnings`. The established shape here is an explicit
  `#[allow(clippy::await_holding_lock)]` above `#[tokio::test]`, because the lock must
  serialize the process environment for the whole body — grep a neighbouring test module
  for its attribute block and copy the convention rather than restructuring the test.
- **Fixture preconditions chain, and a `0 passed` green is not a gate.** Two env vars can
  be required in sequence (`PEER_SHARING_TEST_ROOT` pointing inside managed scratch, then
  `PEER_SHARING_PRIVATE_TMP=1` so Xvfb's socket stays out of the host `/tmp`); set the
  first, re-run, read the *next* panic line. And a suite reporting
  `test result: ok. 0 passed` made no claim about the code at all — make the tests
  execute or state the gate is unexercised.
- **A clippy `SIGSEGV` is a compiler crash, not a findings list.** `could not compile
  <crate> (lib test)` with `signal: 11` produced no verdict; the isolated serial re-run
  was clean with zero errors. Re-run with `CARGO_BUILD_JOBS=1` before reporting lint
  failures, and say the crash did not reproduce.
- **`cargo test -p <crate>` fails for a crate outside the workspace.** `package ID
  specification did not match any packages` means the embedded crate (Android) is not a
  workspace member — run cargo from inside its own directory. Its ABI tests also need the
  cdylib built first and panic `the cdylib was not built at …; run cargo build before this
  test`, which is a precondition, not a defect.
- **Copy an integrated lane's file to its path in the base tree, not the path the lane
  reported.** A worker that hand-restored its own file can leave a duplicate at
  `crates/x/board.rs` when the real location is `crates/x/src/board.rs`; both "exist",
  the build picks one, and review scope silently changes. Diff the integrated tree against
  the base and read the changed-path list — when a pin records `file_count`, an unexpected
  `+2` is stray files rather than new work.
- **A loader that maps an error to the same value as "absent" is fail-open.**
  `read_account` collapsing read/parse/version failure into `None`, plus an `open()` that
  treats `None` as "unclaimed", reopens first-run setup to anyone who can damage the file
  (chmod, truncated write, future version). Fix shape: return `Result<Option<_>, String>`,
  keep the error in a `load_error` field, make `is_claimed()` true when either an account
  exists or a load error is recorded, and guard every claim and credential path with a
  `refuse_if_unreadable()`. Apply the same audit to the settings store, TLS config, the
  deny-list and the account-path override — each was a separate instance of this shape.
  **The spend ceiling is the same shape with a bill attached.**
  `std::env::var("ZEON_BUDGET_USD").ok().and_then(|v| v.trim().parse::<f64>().ok())`
  collapses "operator wrote `5usd`" into `None`, which downstream means *unmetered* —
  so a typo that reads as "budget set" to the human runs uncapped. Parse into a
  `Result` and refuse to start on present-but-unparseable, keep absent-means-unmetered
  as the explicit other branch, and let an empty string read as absent so a blank
  `KEY=` in a `.env` is not an error. Same rule for any safety interlock read from
  the environment: the three states are *absent*, *parseable*, and *corrupt*, and only
  the middle one may proceed.
- **Compaction can silently reset a counter.** A snapshot that re-emits only the *current*
  turn makes replay derive `turns_completed` as 1 for a session with N turns, and the
  pre-existing test asserted N=1 so it could not catch it. Write the multi-turn case:
  build the journal, replay, compact, replay again, require the counter to survive — and
  prove it by reverting the fix and seeing exactly that test go red.
- **A capacity cap with no release path wedges the system.** A `Spawned` slot that `stop()`
  refuses (`NotStarted`) and nothing else despawns holds capacity forever after N spawns.
  A runtime-crate fix is unreachable until the server maps the new error variant in
  `fleet_refusal` **and** exposes the route; a typed error plus an internal method is not a
  user-visible fix. Check the caller exists before calling the defect closed.
- **Check-then-open in the workspace jail is a TOCTOU, not a symlink bug.** Re-canonicalizing
  narrows the race without closing it; the fix is `openat2(RESOLVE_BENEATH)` through a
  directory handle, with every call site moved onto it so the policy applies to all
  callers rather than only the tools.
- **Adding a variant to a closed enum is how you find every consumer — let the compiler
  enumerate them.** Extending `EventPayload` produced `E0004: non-exhaustive patterns` in
  the `kind()` mapper and the field `validate()` pass, mapping arms in the CLI SSE reader
  and the desktop envelope/transcript/view modules. That is the type system working, not
  an obstacle: fix each site and give the new arm a real rule (non-empty fields here, the
  per-kind schema check in its own module) rather than a `_ => {}` that silently drops it.
- **`serde_json` built with `arbitrary_precision` makes `Value` fail `Eq`, so an enum that
  derives `Eq` cannot hold one.** The workspace enables it, so `spec: serde_json::Value`
  failed with "trait bound `EventPayload: Deserialize` is not satisfied" on the *derive*,
  which reads as a serde-derive bug rather than a feature interaction. Carry agent-authored
  JSON as a compact `String` instead: it round-trips byte-exactly into the journal, so a
  replayed payload is what the producer actually emitted rather than a re-serialised
  approximation, and the validator parses it on the way in.
- **An internally tagged enum cannot have a field with the same name as its tag.**
  `#[serde(tag = "kind")]` plus a `kind` field fails with "variant field name `kind`
  conflicts with internal tag". Rename the field and keep the wire name stable with
  `#[serde(rename = "render_kind")]`; do not switch the enum to external tagging to dodge
  it, which changes every existing payload's shape.
- **A model-authored payload is data, never code — enforce it with a closed shape, not a
  filter.** When adding a channel for agent-authored output (a render/chart/panel spec),
  accept only a closed set of kinds, reject unknown top-level keys rather than ignoring
  them, walk the whole value for executable and prototype keys (`innerHTML`, `script`,
  `onload`, `javascript:`, `__proto__`, `prototype`, `<script`, `<iframe`) at every depth,
  and cap encoded size plus per-list counts. Return a **stable error code, never the
  offending value** — an error string that quotes untrusted input is how injection reaches
  a log. Test the deep cases: an injected key nested inside a data point, and a
extra top-level key, are the ones a shallow check misses.
- **An unpriced model must resolve to "no number", never to zero.** A price lookup
returning `0` for an unknown model makes every budget decoration: a new provider runs
unmetered and the ledger reports each turn costing nothing. Carry the absence in the
type (`Price::Unknown` holding no rate payload) so a caller cannot silently pass a
convenient zero, and refuse to run priced work when the ceiling is set but the rate
is not.
- **A pre-call budget projection can deadlock the agent it exists to protect.** With
`spent + last_turn_cost >= limit`, a ceiling smaller than one turn's cost leaves
`spent` at zero forever and the first turn never runs — the budget disables the
product instead of capping it. Permit the turn whenever `spent == 0`, and treat
`limit == 0` as its own absolute refusal: "spend nothing" is an instruction, not an
absent setting (a negative or non-finite dollar value is the absent one).
- **A cost estimate carried across a window rollover blocks the new window.** The
projected figure belongs to the previous turn, which may belong to the previous day;
reset the estimate with the counter, not just the total, and prove it with a test that
records a turn, advances a day, and asserts the next turn is allowed.
- **Round money up and keep it integral.** Micro-USD in `u64`/`u128` with `div_ceil`:
rounding sub-micro costs down makes thousands of cheap turns report zero spend, and
float accumulation drifts from the invoice. Amounts already expressed "per million
tokens" need one division, not a division plus a second scale factor — the double
factor inflates every cost by 1e6 and a `$1 == 1_000_000 µ$` assertion is the cheapest
way to catch it.
- **Prove an interlock by disabling it.** Stub the pre-call check to `if false`, run the
same command, and confirm real tokens are spent. A test that still passes on a no-op
interlock proves the type compiles, not that the ceiling holds. Pair it with an A/B:
the refusal records zero tokens and names its typed reason, and the identical command
without a ceiling answers normally.
- **A rustc ICE inside `dep_graph` is a corrupt incremental cache, not your change.**
`thread panicked while processing panic. aborting.` with `try_mark_green` in the
backtrace and `signal: 6` arrives right after editing a large crate and reads as a
code defect. Clear `target/debug/incremental` or set `CARGO_INCREMENTAL=0` and rebuild
before touching source.
- **A rustup-auto-installed toolchain has no `rustfmt` or `clippy`.** The gates then
report `'cargo-fmt' is not installed for the toolchain …`, which reads as a broken
workspace rather than a missing component. Run
`rustup component add --toolchain <ver> rustfmt clippy` and re-run the gates; do not
drop `fmt`/`clippy` from the checklist to make the run green.
- **A docs checker that only understands claims will flag a design document.** A plan
  legitimately names files and variables that do not exist yet, so the path-existence
  and env-existence checks fire on its `Create` rows. Teach the checker the distinction
  instead of exempting the file: read `Create|Modify|Delete` table rows into a
  planned-path set, and skip the env-existence rule only under `docs/designs/`. Then
  re-run its self-test — the mutation anchor is usually the README sentence just edited,
  and a stale anchor reports a missing anchor rather than testing the check.
- **A committed snapshot UI serves its own captured world, not the product.**
  If the page served at `/` answers chat with `offline snapshot has no data for
  <endpoint>` while `/status` returns 200, the committed asset is a captured
  export (embedded JSON + `window.fetch` shim) being passed off as the live HUD.
  Grep the asset for `zeon-snapshot|captured_from|__realFetch`, strip the snapshot
  block and shim, rebuild (assets are `include_str!`-embedded — an edit without a
  rebuild changes nothing), restart, and re-grep the *served* bytes. A page that
  renders its panels and title is not a live page; `captured_from` pointing at
  another machine's path is the tell.
- **A repo-root `AGENTS.md` and an existing `docs/AGENT.md` are different documents.**
  One may describe the product's *own* agent and its reach; the other is the working
  agreement for a contributor agent editing the tree. Check for the near-identical name
  before creating either, state the distinction in the new file's first paragraph, and
  point each at the other — otherwise a future agent reads the product's capability doc
  as its own instructions and configures the wrong thing.
