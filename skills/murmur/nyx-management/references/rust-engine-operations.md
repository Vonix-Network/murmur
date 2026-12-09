# Nyx Rust engine — build, deploy, verify

Applies when `systemctl cat nyx` shows `/opt/nyx/bin/nyx-rs serve`. Everything here was
measured on the live host; none of it is inferred from the repo.

## Layout

| Item | Path |
|---|---|
| Authoring repo | `/home/vibegonex/DEV/nyx-rs`, remote `origin` = `github.com/Vonix-Network/nyx-rs`, **default branch `master`** |
| Deployed binary | `/opt/nyx/bin/nyx-rs` (+ `nyx-voice` for the worker) |
| Config | `/opt/nyx/etc/nyx.yaml` (env-var NAMES only, never values) |
| Persona | `/opt/nyx/docs/SOUL.md` (+ `SOUL.discord.md` / `SOUL.web.md` overlays) |
| Crates | `nyx-core` `nyx-llm` `nyx-mcp` `nyx-agent` `nyx-discord` `nyx-http` `nyx-knowledge` `nyx-cli` |

`nyx-core` has no I/O, clock reads or env lookups — that is what makes the hot paths
benchmarkable. Protocol translation lives at the `nyx-llm` transport boundary.

## Deploy cycle

**Step zero: prove your base is `origin/master`, not a stale branch.** A detached worktree or
a long-lived local branch pins whatever commit it was created from, and a build from it
silently ships a tree MISSING every merge that landed since. Measured cost: two deploys
verified `READY (11 checks passed)` and a 10/10 live eval, and had replaced a gateway binary
that carried merged work with one that did not — because the build base was 64 commits behind
`master`. Readiness and eval cannot catch this: the missing feature is simply absent, and
absent features answer nothing rather than erroring.

```bash
cd <worktree>
git fetch origin -q
git rev-list --count HEAD..origin/master   # must be 0 — anything else is a stale base
```

- **Cut the branch from `origin/master`, not from local `master`** — a local `master` that is
  only ever fast-forwarded by hand goes stale without any warning.
- **Always report which ref the binary came from**, as a commit SHA, and rebuild that exact
  SHA afterwards to show the artifact reproduces. "Built from the repo" is not a provenance
  claim.
- **The worker binary is a free provenance check.** Rebuild `nyx-voice` from the candidate ref
  and `sha256sum` it against the deployed `/opt/nyx/bin/nyx-voice`: byte-identical output
  proves the merged voice work is physically present in the tree you are deploying, without
  running any voice test.

Then:

```bash
cd /home/vibegonex/DEV/nyx-rs
cargo fmt --all
cargo build --release --offline          # ~65 s warm
cargo test --workspace --offline          # expect all green
cargo clippy --workspace --all-targets --no-deps --offline -- -D warnings
sha256sum target/release/nyx
scp -q target/release/nyx vps:/root/deploy-stage/nyx
```

**Stage to `/root/deploy-stage/`, never to `/tmp`.** `/tmp` on the prod host is a shared
tmpfs (822 MB) that several workloads fill — measured at 100% used with multi-hundred-MB
`/tmp/hyatlas-*` and `/tmp/bot-migrate-*` directories belonging to other jobs. A `scp` of an
~7 MB binary then fails with `write remote … Failure` and, if you were mid-command, the
deploy looks like a binary problem. Check `df -h /tmp` before blaming the artifact, and do not
clear other jobs' directories to make room — use `/root` instead. The same trap truncates a
large `.zip` download to a small file that still passes `file` as a zip; verify
`bytes=` against the expected size before extracting.

Then on the host, **validate the staged binary against the live config BEFORE installing**.
There are two distinct checks and only the second is the real one:

```bash
set -a; . /etc/nyx.env; . /etc/nyx-pg.env; set +a
export NYX_WIKI_PATH=/opt/veltsupport/wiki
/root/nyx-stage check --config /opt/nyx/etc/nyx.yaml     # must print READY, exit 0
```

That run proves the CONFIG is sane. It does not prove the service user can run the
candidate, because root can read env files and traverse paths that `nyx` cannot. Run the
self-check as `nyx` too, from a root-owned wrapper — `nyx` cannot source `/etc/nyx.env`
(`Permission denied`), so the env must come in as unit `EnvironmentFile=`s:

```bash
# /root/stage-check.sh (mode 700) — prints the check report, no secret values
systemd-run --unit=stagecheck --collect --wait \
  --property=User=nyx --property=Group=nyx --property=WorkingDirectory=/opt/nyx \
  --property=EnvironmentFile=/etc/nyx.env --property=EnvironmentFile=/etc/nyx-pg.env \
  --property=EnvironmentFile=/etc/nyx-closerouter.env --property=EnvironmentFile=/etc/nyx-control.env \
  --property=Environment=NYX_CONFIG=/opt/nyx/etc/nyx.yaml \
  --property=StandardOutput=journal+console \
  /bin/sh -c "/opt/nyx/bin/nyx-rs.candidate check --config /opt/nyx/etc/nyx.yaml 2>&1 | tail -20"
```

Getting output back from that wrapper is the fiddly part, and the failed shapes are worth
recognising so you do not burn cycles: `--pipe` returns the journal's unit lines only, a
bare `systemd-run` with no `--wait` exits before the child prints, and
`StandardOutput=file:` yields an empty file. **`--wait` plus
`StandardOutput=journal+console` plus a `/bin/sh -c "… | tail -20"` inner command is the
combination that returns the report**; `--wait` alone is enough to get the exit code.

`status=203/EXEC` from that wrapper is not a bad binary — it means the service user cannot
execute the path. `/root` is `0700`, so a candidate left at `/root/deploy-stage/nyx` fails
under `User=nyx` even though it runs fine as root. `install -m 0755` it to a directory the
service user can traverse (`/opt/nyx/bin/nyx-rs.candidate`) and check that path instead.

A `READY (11 checks passed)` here is the cheapest possible guard — it catches a bad config,
a missing key, a catalogue mismatch and an unreadable persona without touching the live
service. Install only after it passes:

```bash
install -m 0755 /root/nyx-stage /opt/nyx/bin/nyx-rs.new
mv -f /opt/nyx/bin/nyx-rs.new /opt/nyx/bin/nyx-rs
chown root:root /opt/nyx/bin/nyx-rs; chmod 0755 /opt/nyx/bin/nyx-rs
systemctl restart nyx-control; sleep 3; systemctl restart nyx; sleep 12
systemctl is-active nyx nyx-control
journalctl -u nyx -n 5 -o cat | grep -E 'knowledge lane|worker ready|READY as bot'
```

Install to a `.new` name and `mv` into place: a direct `install` over a running binary
fails `Text file busy`.

**Accept on the FRESH ready line**, not a remembered one. `worker ready … model=… tools=N`
and `READY as bot user=…` persist from earlier boots; take the newest, or compare its
timestamp with the restart.

### Take a pre-image, and verify against REAL TRAFFIC

A `READY (11 checks passed)` proves the binary boots; it says nothing about whether the
fix works. Before installing:

```bash
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
install -d -m 0755 /opt/nyx-backups
cp -p /opt/nyx/bin/nyx-rs /opt/nyx-backups/nyx-rs-pre-<tag>-$STAMP
cp -p /opt/nyx/etc/nyx.yaml /opt/nyx-backups/nyx.yaml-pre-<tag>-$STAMP
sha256sum /opt/nyx-backups/nyx-rs-pre-<tag>-$STAMP      # must equal the live hash
```

Rollback is then `cp -p` both files back + `systemctl reset-failed nyx && systemctl restart
nyx nyx-control`. Quote the pre-image path in the report; a rollback instruction the owner
cannot find is not a rollback.

After the restart, drive ONE real turn through `/chat`, then read the turn log back and
confirm the field you changed now carries a real value:

```python
rows=[json.loads(l) for l in open("/var/log/nyx/turns-admin.jsonl") if l.strip()]
post=[r for r in rows if (r.get("ts") or "") >= DEPLOY_TS]   # SELECT BY ts, NOT by user
```

**Select post-deploy rows by `ts`, not by `user`.** Turn-log `user` and `session` are salted
hashes, so filtering on the id you sent matches nothing and reads as "the turn was never
recorded" — a false negative that costs a whole second diagnosis. Compare against
`systemctl show nyx -p ActiveEnterTimestamp`, and remember the log is append-only: older rows
still carry the OLD behaviour and will look like a failure.

Measured shape of a good deploy: 0.0% cache across 522 prior turns → 95.0 / 77.0 / 76.3% on
three consecutive post-deploy turns. Report the before number and the after number from the
same log, not a hand-picked best turn.

### A fix that makes a dead knob live must not change its value in the same deploy

A config key that was never read has been *behaving* as whatever literal the code used. If
`max_tool_result_chars: 2500` was dead behind a hardcoded `10_000`, then shipping the wiring
AND the smaller value at once cuts tool payloads 4x at the same moment as your real change,
and any quality regression is unattributable to either.

Set the key to the literal, write the reason in a comment next to it, and cut the real value
as its own separately measured change. Say explicitly in the report which value you preserved
and why — an owner reading "2500 in config" needs to know the effective bound was 10000.

## Prove the deployed byte from a ref

The live binary must be reproducible from a commit, or the only copy of production
behaviour is one disk. Rebuild the ref in a throwaway worktree and compare hashes:

```bash
git worktree add --detach $SCRATCH/pin HEAD
CARGO_TARGET_DIR=$SCRATCH/pin-target cargo build --release --offline  # from that dir
sha256sum $SCRATCH/pin-target/release/nyx      # must equal /opt/nyx/bin/nyx-rs
git worktree remove --force $SCRATCH/pin; git worktree prune
```

Byte-identical output is the proof. When it differs there are **two distinct causes** and they
need opposite responses:

- **Uncommitted edits in the tree** — the deployed binary carries behaviour no commit records.
  Find those edits and commit them before doing anything else, because every later comparison
  is meaningless until the tree and the artifact agree.
- **HEAD has advanced past the deployed binary.** Rebuild HEAD and the hash will NOT match the
  live binary even though the tree is clean — because other commits landed after the deploy.
  Rebuilding HEAD therefore produces a candidate carrying `git log --oneline <deployed-pin>..HEAD`,
  which can be a large unreviewed batch. This is the normal state on a tree that several
  sessions touch, so check `git log` before assuming uncommitted edits — hunting for dirty
  files when HEAD simply moved wastes a cycle and, worse, invites "fixing" the hash by
  recreating a commit that already exists.

**Give each rebuild its own `CARGO_TARGET_DIR`; parallel worktrees sharing `target/` produce
hashes from the wrong source.** Note the binary is named `nyx`, not `nyx-rs`, and lives at
`target/release/nyx`; `sha256sum …/release/nyx-rs` fails with "No such file or directory" and
reads like a missing build.

### Re-run the gates at the FINAL SHA, after any rebase

A rebase that resolves doc conflicts can leave the tree green-but-unproven: the test binary
from the pre-rebase build does not describe the post-rebase source. After `git rebase
origin/master` (and after merging your own PR), re-run `check_text_hygiene` / `fmt --check` /
`test --workspace` / `clippy -D warnings` **at the new HEAD** and record that SHA next to the
results. A workspace test count that MOVES between two builds of "the same" fix is the signal
that the bases differed — 1,041 vs 1,107 here, and the 66 extra were the merged voice tests.

### A parallel session can commit into the same tree mid-work

Reading `git status` once at session start is not a lock. On a tree another session also
commits to, HEAD can move and `etc/` can gain uncommitted edits **while you work**, and a
commit you make late in the session will sit on top of work you never reviewed. Before any
commit or deploy in a shared tree, re-read `git log --oneline -3` and `git status --porcelain`
and reconcile what you expected against what is there. If HEAD moved, say so explicitly and
name the commits that are not yours — the owner needs to know the deploy now carries them.

### The DEPLOYED config can be newer than the repo's config

The repo's `etc/nyx.yaml` is a template; the live `/opt/nyx/etc/nyx.yaml` is edited in place on
the host as routes and knobs change. They diverge in both directions, and `diff` them before
any deploy that touches config:

```bash
diff <(git show HEAD:etc/nyx.yaml) <(ssh vps 'cat /opt/nyx/etc/nyx.yaml')
```

Measured: the live config carried a second provider route (with its own credential env var),
a raised `max_tool_result_chars`, enforced session TTL/idle values, and an injection-prefilter
flag — none present in the repo copy. Shipping the repo config in that state would have
silently removed a fallback route and changed a bound.

**Deploy the BINARY alone unless config is the thing being changed.** Copy the binary, leave
`/opt/nyx/etc/nyx.yaml` untouched, and prove it with an md5sum before and after (the digest
must be identical). A "deploy latest" instruction from the owner means the code, not a config
overwrite.

## `nyx check` — the readiness gate

Eleven checks: config parse, blockers, each provider key's PRESENCE (names only), tool schema
validity, allowlist-vs-catalogue, knowledge corpus page count, tool-lane resolution, persona
readability, model route. Exits **78** (`EX_CONFIG`) on any fatal, so `ExecStartPre` fails the
unit instead of restart-looping into the same wall.

Two things to know:

- **`check` needs the same env the unit has**, including `NYX_WIKI_PATH`. Run it with the env
  files sourced or the corpus reads 0 pages and you chase a phantom.
- **A check that reports a failure but does not set the fatal flag is invisible.** Grep the
  source for where the fatal flag is set versus where `report.push` happens; a mismatch row
  without the flag lets `ExecStartPre` start a service its own report rejected. Prove the gate
  by breaking one input and requiring exit 78.
- **`check` validates the PRIMARY route only.** It prints
  `model route = <primary> on <mode>` and never inspects `agent.fallback_models`, so a
  fallback whose named credential env var is unset passes readiness and then dies 401 on the
  first failover. Verify a new fallback yourself: build the chain in-process and assert both
  the resolved env-var NAMES per link and that each link reports usable keys.

## ONE control plane, in-process — do not start a second control unit

`nyx.service` runs `serve --control 127.0.0.1:3198`, so the control plane is **in the bot
process**. That is the deployed design and the repo pins it (`the_unit_starts_the_bot_with_
the_control_plane` in `crates/nyx-cli/tests/unit_file.rs`). A separate unit running
`control --addr 127.0.0.1:3198` does not add a control plane: it **races for the socket** with
the gateway, and whichever binds second dies `78/CONFIG` with
`could not bind 127.0.0.1:3198: Address already in use`. Which one wins is decided by start
order.

- **`is-active` cannot tell you which one is serving.** Measured with both units up: the
gateway read `active` while the standalone unit owned the socket, so the admin UI and website
chat pointed at a process the bot was not driving. Two `active` units is the symptom of a
planted defect, not a healthy pair.
- **Ask the socket who owns it, and compare with the intended unit's MainPID** — this is the
  only check that answers the question:

```bash
ss -tlnp | grep 3198
grep -c 'could not bind 3198' <(journalctl -u nyx -o cat --since '-10 min')  # must be 0
journalctl -u nyx -o cat | grep 'control plane sharing the bot process'        # the healthy line
```

- **Recovery is a stop, not a restart of both**: `systemctl stop nyx-control` (leave it
  disabled so it does not return on boot) then one `systemctl restart nyx`. Restarting both, as
  the multi-process era required, recreates the race.
- **Pin it in the tree** so a redeploy cannot reintroduce it: a test that reads every
  `systemd/*.service` and fails when a unit runs the engine with `--control`/`--addr` but does
  not `serve`. Prove it red by dropping the second unit file back in and green after removing it.
- The standalone unit is **not in the repo** — it is host state that a repo-driven deploy does
  not create and does not clean up. Verify `ls /etc/systemd/system/nyx*.service` against the
  repo's `systemd/` on every deploy.

Deploy sequence that keeps this property intact:

```bash
systemctl stop nyx-control          # once; disabled, so it stays down
cp -p /opt/nyx/bin/nyx-rs.candidate /opt/nyx/bin/nyx-rs.new
mv -f /opt/nyx/bin/nyx-rs.new /opt/nyx/bin/nyx-rs
systemctl restart nyx && sleep 20
ss -tlnp | grep 3198                # owning PID must be nyx.service's MainPID
```

## A diagnostic must read the source the SERVICE reads

The unit gets its secrets from `EnvironmentFile=`. A shell does not. So any tool that
answers "is this configured" by calling `std::env::var` tells the operator **"NOT SET"
about a key that is working in production**:

```bash
env | grep -c CELERIS_API_KEY      # 0 in a shell
grep -c CELERIS_API_KEY /etc/nyx.env   # 1 — what systemd actually loads
```

Both `nyx check` and the TUI had this bug, so a healthy deployment reported `NOT READY`
and the console showed a missing credential for a live route. The operator's reasonable
reaction is to re-enter a key that was never absent — and a tool that manufactures work
is worse than one that reports nothing.

- **Resolve names against the process env FIRST, then each `EnvironmentFile` in order.**
  Process env winning matches how systemd and a deliberate shell export both say "use this".
- **Report the SOURCE, not just the state.** `set (env file, 29cc5ced)` answers the question
  the operator was actually asking; a bare `SET` invites "but where?".
- **Parse env files, do not source them.** A sourced file executes commands. Read
  `KEY=value` lines, trim `export ` and surrounding quotes, skip comments and blanks, and
  treat an empty value as absent.
- **Fingerprint, never display.** An 8-hex digest lets an operator tell two keys apart
  without the value reaching a screen, a log, or a support screenshot. This is a display
  aid, not a security control — any stable short hash works.

### Writing one key safely

A console that rewrites a credentials file is one blank line away from deleting the others.
The writer must be: **backup first, replace exactly ONE line, preserve every other byte,
write to a sibling temp file, chmod 0600, then rename.** A failed backup aborts the write.
A crash mid-write must not leave a truncated env file that takes the service down.

Test the properties, not the happy path: other keys survive, a replacement does not
duplicate, mode is `0600`, exactly one backup exists and holds the OLD content, and an
empty value is refused rather than written.

## A diagnostic that draws no input is a dead console

A prompt mode that sets a state flag and updates the help text, but never renders the
buffer, is indistinguishable from a frozen application: the operator types and nothing
happens. Both the provider prompt and the key prompt shipped this way.

- **Give the prompt its OWN layout row** and add that row to the height calculation.
  Overlaying the status line hides the status; overlaying the help line hides the
  instructions for the very prompt being typed into.
- **Mask secrets but show the name.** `NAME=` plus one `*` per typed character. The name is
  what the operator needs to confirm; the value is what must never enter scrollback or a
  screenshot.
- **Every interactive mode needs a footer that names ITS keys.** A tab whose actions are
  unadvertised does not exist to the operator — a full CRUD shipped and was reported as
  absent because the footer said only "tab next · move · quit". Pin it with a test that the
  footer contains each documented key, and verify that test FAILS against the old footer.
- **Verify rendering on a real pty, not by reading the code.** `script -qec "stty rows 40
  cols 120; <binary> tui" /dev/null` captures what actually reaches the screen — with no
  `stty` the terminal has no dimensions and every frame renders blank, which looks like the
  bug rather than the harness. Assert the visible text is present and the secret is absent
  from the captured bytes.
- **A guarded entry point silently no-ops from the wrong context.** `begin_provider_prompt`
  returns `false` unless the Providers tab is active, so a test that opened it from Status
  exercised nothing and passed. Set the precondition in the test and assert the guard's
  return value.

## systemd hardening that breaks file writes

`nyx-control.service` runs `ProtectSystem=strict`, which mounts `/etc` **read-only** and then
re-opens only the paths in `ReadWritePaths`. A single-FILE entry
(`ReadWritePaths=/etc/nyx.env`) makes that file's **content** writable but leaves the
**directory** read-only, so the usual atomic writer fails:

```
write env tmp: Read-only file system (os error 30)
```

The temp file is a sibling, and the rename needs directory write. Fix in the writer, not the
sandbox: probe whether the parent directory is actually writable (create and delete a dotfile),
fall back to an in-place write of the target file when it is not, and keep the
stage-then-rename path for hosts where the directory *is* writable. Do NOT widen
`ReadWritePaths` to the whole directory to make a temp file work.

## Knowledge lane: the DB connection is separate from the MCP lane

The Rust engine reads Postgres **directly** (`NYX_PG_CONN` + `NYX_PG_TENANT`) for item,
recipe, quest, mod and FAQ answers, and separately calls the MCP backend for the
`vonix_*` tools it does not implement locally. Both can be down independently.

- **An unset DSN is a silent quality collapse.** The only signal is one boot line:
  `WARN knowledge lane: no NYX_PG_CONN — gameplay answers will come from the local corpus
  only`. The bot still answers, from wiki prose alone, so nothing looks broken. Check that
  line on every restart and treat its absence as a deployment requirement.
- **Give the bot its own READ-ONLY role**, never the web app's write-capable credential and
  never `sudo -u postgres`. `SELECT` on the read surfaces only, `CONNECT` + `USAGE` on the
  schema, and prove the write path is refused by running a `DELETE … WHERE false` as that
  role and requiring `permission denied`.
- **The DSN value contains spaces, so it MUST be quoted in the env file.** An unquoted
  `NYX_PG_CONN=host=… user=… password=…` is split at the first space by BOTH `. file` and
  systemd's `EnvironmentFile` — the variable arrives truncated (`dsn_len=14`) and every
  connection fails `fe_sendauth: no password supplied` while the file looks correct.
  Write it as `NYX_PG_CONN="host=… …"` and verify by sourcing and printing `len`, not by
  eyeballing the file.
- **A per-surface env file beats widening the main one.** `/etc/nyx.env` stays `0600 root`
  for secrets; put the read-only DSN in a `root:<service-group> 0640` file
  (`/etc/nyx-pg.env`) added as a second `EnvironmentFile=`. The service user reads it
  without gaining access to any provider key.

## Cross-check BOTH tool lanes before believing a tool works

A tool can be healthy on one lane and dead on the other. The Rust engine
serves the knowledge tools **locally** and falls back to MCP for the rest, so a
live turn that used the local lane proves nothing about the MCP lane — and vice versa.

Signature of a broken MCP lane hiding behind a working local one:
`mcp tool vonix_item_search failed: HTTP 500 {"error":"internal_error","message":"Tool
handler raised an exception."}` in `/var/log/nyx/nyx-eval-run.log`, while live turns show the
same tool succeeding. Write the error to the backend log, not the bot's:

```bash
journalctl -u venary --since '-20 min' -o cat | grep -iE 'error|exception' | tail
```

The backend log names the real cause (a column that does not exist, a `not_found`, a
permission error). Fix it in `/var/www/VenaryService`, `node --check` the file, then
`systemctl restart venary` and poll `http://127.0.0.1:3199/mcp/velt/health` for 200.

## Editing this repo: three mechanical traps

None of these are logic bugs, and each one wastes a build cycle when it lands.

**Anchor a `patch` on a MULTI-LINE block, never a single line plus a trailing blank.**
Anchoring on `fn foo() {` (with the newline after it) and replacing with a longer block
has repeatedly produced `fn foo() {    let x = …` on one line, or a duplicated `#[test]`
above the existing one, or a lost brace — all of which compile-fail or, worse, silently
merge two functions. Take the whole construct (signature plus its first body line) as the
anchor, then `cargo fmt --all` and READ THE DIFF. To append a test, anchor on the last
unique multi-line construct in the module rather than the closing brace.

**Write long commit messages to a FILE and use `git commit -F`.** A `-m "…"` message
containing an apostrophe or a double quote breaks the shell: the quoted span ends early and
the remaining words become pathspec arguments, so git fails with
`error: pathspec 'compile' did not match any file(s) known to git` and the commit does not
happen. Any message that quotes a shipped string (which is exactly the message worth
writing) needs `-F`.

**Check `git ls-files` before `rm -rf` on a directory in the tree.** Deleting a scratch
examples/ directory also removes a COMMITTED example from the same folder, and the loss only
surfaces later as a missing file in a diff. Remove the specific files you created, or
grep the directory against `git ls-files` first.

**A repo with no `user.name`/`user.email` set fails the commit, not the work.** `git commit`
returns `Author identity unknown` and the staged fix silently does not land — the tree looks
complete, so a later `git log` check is the only thing that catches it. Either set the identity
locally (`git config user.name "$(git log -1 --format=%an)"` / `user.email` likewise, matching
prior history) or pass `-c user.name=… -c user.email=…` on the commit. Read `git log --oneline
-1` afterwards as proof the commit exists.

## Red/green a BEHAVIOUR fix at the tool-call boundary

Some pipeline defects are not testable in a unit module because the shape only exists
after several rounds: an intent-only reply shipped as the final answer, a reply table
never converted, a truncated read that looked complete. These are still gate-able
deterministically — the e2e harness drives the REAL pipeline against a scripted mock
provider over real HTTP (`crates/nyx-cli/tests/e2e.rs`).

**Script the provider by CALL INDEX, not by prompt content.** A closure holding an
`AtomicUsize` returns reply #0 for the first request and #1 for the rest, which is the
only way to model "the model announces, then answers":

```rust
let calls = Arc::new(AtomicUsize::new(0));
move |_m, _p, body| {
    let i = calls.fetch_add(1, Ordering::SeqCst);
    let text = if i == 0 { first } else { second };
    …}
```

**Record the tool-schema COUNT per request.** That one number proves whether a retry
withheld tools, and it is the assertion that makes "a second chance is for writing, not
searching" checkable rather than aspirational:

```rust
let offered = parsed.get("tools").and_then(Value::as_array).map(|a| a.len()).unwrap_or(0);
// …then assert *offered.last().unwrap() == 0
```

**Assert the call COUNT, because a fix that fires on good input is a cost regression.**
A detector widened to catch announcements also caught a legitimate answer that merely
began with narration, and the only visible symptom was one extra provider call. An
existing e2e test asserting `provider_calls == 2` caught it; nothing else would have.
Every new suppression/retry rule needs a companion "a real answer costs no extra call"
test.

**A fixture question that trips an unrelated gate masks the behaviour under test.** An
announcement test questioned "list every server" and got replaced by the cross-pack
gate, so the assertion passed for the wrong reason. Name the pack in the fixture question
("is Aetherbound down") so the gate you are testing is the first one that fires; read the
returned `reason` in the failure message to see which gate answered.

**Two announcements in a row is its own case.** A single retry covers "announced, then
answered"; a model that announces twice still has to produce something safe. Decide
explicitly which copy the player gets (the ask-a-narrower line beats an empty reply) and
pin it with a test, because the tempting implementation keeps the first promise
("keep the original if the retry is worse") which is the original defect.

## Fix the formatting where the model's own output is rendered, not only where tools return

A converter wired into the tool-result path does not touch the assistant's final answer.
Result: every comparison table the model writes itself ships with literal `|---|` rows,
while the tool path is provably converted — so a spot-check of the tool lane reports
"formatting fine" and the player still sees markup.

- **The reply layer is the last formatter** (`discord_block_format` → `render_paste_links`)
  and it is the only place a conversion applies to BOTH sources. Put it there, and keep the
  tool-layer pass too (an unconverted table in a tool result is summarised as a table).
- **Count the render, not the intent.** `grep -c '|---'` over the reply is the measurement;
  "the converter is wired" is not. Measured: 12 raw rows / 2 separators on the deployed
  build, 0 / 0 on the candidate, same question.
- **Formatting defects that only bite in the channel:** an odd number of ``` fences makes
  Discord reject the message tail; `•` renders narrower than `**bold**` on mobile; a 9-column
  table becomes a wall; and `@everyone` inside a model-generated cell pings the server —
  neutralise it in label cells too, not just detail cells.

## An accidental finding needs the deploy question answered before it is a fix

When the working tree has moved ahead of the deployed binary, a fresh candidate build
therefore contains **every commit since the deploy**, not just yours. Measured: HEAD was
seven commits ahead, carrying a prefilter change, session-TTL enforcement, fallback-key
handling and a large new TUI — none reviewed in this session.

- **Diff `git log --oneline <deployed-pin>..HEAD` before calling the candidate shippable.**
  "My fix is in here" and "only my fix is in here" produce the same green build.
- **Prove behaviour on a spare loopback port instead** (`control --addr 127.0.0.1:319x` with
  `NYX_WIKI_PATH` and `NYX_TURN_LOG` pointed at scratch), and report it as "proven, not
  deployed" with the carried-commit list. Deploying unreviewed work to a public bot is an
  owner decision, not a build step.
- **The same applies to a persona edit, which ships without a rebuild.** A `SOUL.md` change
  goes live on the next restart and carries nothing else, so it is separately deployable —
  and so is separately attributable if it regresses.

## The corpus page cap is a COMPILED CONSTANT — check it before promising a bigger corpus

`WikiRecall::load(root, max_files)` takes the cap as an argument, and the callers pass it
as a literal. Measured: `6000` appeared in **four places across three call sites** (the
`serve` pipeline, the readiness gate, and both bench corpus modes). Consequences worth
knowing before you plan a corpus expansion:

- **It is not a config key.** No `nyx.yaml` knob and no env var reads it, so "raise the
  cap" is a code change and a deploy, not an edit on the host. Verify with
  `grep -rn 'WikiRecall::load\|FastIndex::load' crates/` rather than looking for a setting.
- **Exceeding it truncates silently, by sorted path.** `collect()` stops at `max` and the
  readiness gate only asserts a NON-ZERO count, so a corpus over the cap boots `READY` while
  whole directories past the cut are missing from the index. Nothing in any log says so.
  Compute `pages_on_disk + pages_to_add` against the cap BEFORE generating a batch.
- **Collapse it to one constant while you are in there.** Raising one literal and leaving
the serve path on its own copy is the failure mode the multiple literals invite; a single
  `pub const MAX_CORPUS_FILES` read by every call site makes the number auditable.
- **One page on disk is not one indexed page.** `_meta/`, `raw/`, `.git`, `node_modules`
  and `target` are skipped by `SKIP_DIRS`, so a tree of 6,600 files loading 6,599 pages is
  the skip working, not truncation. Compare against the *non-skipped* count before
  reporting a shortfall.

Raising the cap is cheap in memory — measured on a 1.6 GB host, a 1,036-page increase
(5,563 → 6,599) left the process at **35.8 MB RSS, below the 39.6 MB it held with fewer
pages**, because page bodies are small and the postings dominate. Do not argue capacity
unless the pages are large.

### A test for a constant must be behavioural, or clippy rejects it

`assert!(MAX_CORPUS_FILES >= 12_000)` fails `clippy -D warnings` as
`assertions_on_constants` — correctly, because it can never fail on a compiled binary. Pin
the value through the loader instead: write a corpus **larger than the old cap** to a temp
dir and require `WikiRecall::load(&dir, MAX_CORPUS_FILES).count()` to equal the full file
count. That fails with the real symptom ("loader dropped pages below the configured cap")
when the constant regresses. Prove the gate red first by setting the constant back to the
old value and running the single test, then restore and re-run green — a cap test that
only ever ran at the new value proves nothing.

## Two lanes can serve the same tool with different fields

When a tool is implemented both locally in Rust and in the MCP/JS backend, the local arm
shadows the backend, and the two payloads drift. Measured: `vonix_modpack_mods` in the JS
lane returned `total_installed` beside its bounded row list; the Rust lane returned only
`results`. The bot then answered "how many mods does this pack have" with a page size, or
refused — and the refusal was *correct behaviour on a bad payload*, not a prompt problem.

- **When a counting/threshold question is refused, diff the two implementations before
  touching the persona.** Compare the fields each lane returns, not just the tool name.
- **Never derive a total by counting returned rows** — the query carries `LIMIT`. Add a
  `SELECT count(*)` constant taking the same tenant/filter parameters, and return
  `count` / `total` / `truncated` plus a one-line `note` naming which field is the total.
- **Cover the new SQL with the existing tenant-filter test** so a second query cannot ship
  without `tenant_id = $1`.

## Provider returns empty content

A hard question can come back with **zero** content rather than a refusal, which the
pipeline reports as `reason=empty` and replaces with a generic fallback line. Verify it is
not systematic by re-asking the same question several times: intermittent empties are the
provider (measured 2 of 4 identical requests), a 100% rate is your request shape (check
`enable_thinking` and `max_tokens`).

The retry shape: treat `text.trim().is_empty() && tool_calls.is_empty()` as a blank, NOT as
an answer, and retry once on the same link before returning. Two constraints on that
predicate — a **tool-call-only round is a normal step** in a multi-turn loop and must never
be retried (it would double every tool round), and a blank returned with no remaining
deadline budget must pass straight through rather than buying a call that cannot run. Do not
escalate a still-blank answer to a different model: that pays a second full round trip for
the same hard question and returns the same blank.
