# Swapping the live support-bot engine under a running Discord token

Replacing the process that answers players while preserving the bot identity,
the token, and every setting. This is the procedure that worked, and the defects
that only appeared once real traffic hit it.

## Order of operations

Do these in order. Each one can refuse the swap, which is the point.

1. **Build and gate the candidate on the dev host.** `cargo build --release`,
   `cargo test --workspace`, `cargo clippy --workspace --all-targets --no-deps -- -D warnings`.
   A clean clippy on the workspace is not optional: it catches the dead field and
   needless-borrow class that makes a "fast" rewrite slower.
2. **Run the candidate against the LIVE config, not a fixture.** Point it at
   `/opt/nyx/etc/nyx.yaml` and require `check` to pass config + blockers + the
   knowledge corpus. This single step caught two defects that every unit test
   passed straight through (see below).
3. **Hashes on both sides.** `sha256sum` locally, `scp`, `sha256sum` remotely, and
   compare. A silently-not-landed `scp` leaves the OLD binary running while the
   deploy appears to succeed — verify the hash of the installed file, not the
   transfer's exit code.
4. **Back up the units and the config** into a timestamped directory, and write a
   `rollback-<service>.sh` that restores both and restarts. Generate the rollback
   script at backup time, not in an emergency.
5. **Rewrite the unit with the settings preserved verbatim.** Same
   `Environment=` values, same `EnvironmentFile=` files, same `User=`. Only
   `ExecStart` and the `ExecStartPre` asset checks change.
6. **`daemon-reload`, restart, and read back.** `is-active` on both units, the
   `READY as <bot>` line naming the SAME bot id, and the control port listening.
7. **Run a real question set** through the control plane and score it against the
   previous engine before declaring victory.

## Settings to preserve

The env-var scaffolding is the contract with everything around the bot. Copy it
verbatim rather than retyping:

```bash
systemctl cat nyx | grep -E '^Environment|^EnvironmentFile|^User|^WorkingDirectory'
```

`NYX_GUILD_ID`, `NYX_ALLOWED_CHANNELS`, `NYX_REQUIRE_MENTION`, `NYX_QUEUE_MAX`,
`NYX_GUARD_LOG_PATH`, `NYX_POLICY_PATH`, `NYX_TURN_SOURCE`, `HOME`, plus
`/etc/nyx.env` and the provider key env-file. The token comes from those files —
never inline it, and never re-mint it. A shared token means the old process MUST
be stopped before the new one opens the socket, or the two invalidate each
other's session.

## Two units, not one

The Discord bot (`serve`) and the website control plane (`control`) are separate
services with separate restart domains. A cutover that replaces only `serve`
leaves the website chat answering from the old engine — check for both:

```bash
systemctl list-units --all | grep -iE 'nyx'
ss -ltn | grep 3198   # control plane
```

## Defects that only appear against the live config

### The deployed YAML is not necessarily valid YAML

A hand-rolled shim parser tolerates Python-style implicit string concatenation:

```yaml
notice: "a long sentence that wraps, "
        "and continues here."
```

Each line is a COMPLETE scalar, so the second is a stray document node and strict
parsers reject the file. The shim silently drops the continuation, so the running
service sends a truncated string and nobody notices for weeks.

- Validate with `python3 -c 'import yaml; yaml.safe_load(open(path))'` before
trusting any config that only one parser has ever read.
- Join the pair into one scalar, then RE-PARSE before writing. Refuse to write
  unvalidated YAML.
- When the fix lands, print the corrected values so the truncation is visible in
  the evidence, not just asserted as fixed.

### An allowlist check that compares a composite string

A fallback-chain entry is `model|api_mode|base_url|key_env`. The allowlist holds
model ids. Comparing the whole pipe-joined entry against the id list rejects every
real deployment config and the binary refuses to boot — while the same check
passes in tests that use bare model ids.

Rule: **any allowlist membership test compares the field the allowlist is about,**
and a composite config value must be split first. Test with a real
`model|mode|url|env` string, not a synthetic bare id.

## Behaviour defects that only real traffic surfaces

### A persona-echo guard that refuses legitimate answers

Matching an N-word window of the reply against the persona's N-grams catches
support boilerplate: an answer ending "open a ticket in the support channel and
staff can pick it up" shares a long window with the system prompt and gets
replaced by the refusal line. The guard is correct in principle and wrong in its
threshold for this corpus.

Fix by **allowlisting the boilerplate family**, not by raising N or deleting the
guard:

- enumerate the actual overlapping windows by tokenising both strings and
  intersecting the n-gram sets — do not guess which phrase matched;
- add each window to an allowlist checked BEFORE the persona comparison;
- keep a negative control that a genuine instruction dump still refuses.

A guard that fires on ordinary phrases is worse than no guard: players get a
refusal for a correct answer, and the reason field says `refused`, so it looks
like a knowledge gap from the outside.

### Abstention that asks a question already answered

A gate that abstains when several pages match the same subject must first check
whether the QUESTION named the pack. "Who is the Queen of Thoraxis?" contains the
discriminator, so abstaining with "which server?" is wrong. This only works if
the pack's own dimension and item names are registered as aliases — a pack that
exists in the corpus but not in the alias table can never be discriminated.

### A grounding gate that judges each message in isolation breaks every follow-up

Same gate, opposite failure. A continuation carries no subject of its own:

> player: how much RAM does <pack> need?
> bot:    <correct answer>
> player: reformat that as a short list
> bot:    "Which pack do you mean? I won't guess."

The second turn names no pack, so an isolation-only gate sees an unscoped
question and blocks a request that is perfectly well scoped *by the conversation*.
This reads as the bot forgetting the session, and the natural first guess — that
reasoning effort or the model is at fault — is wrong. Check the gate first.

Fix by threading the packs established by earlier turns into the check, not by
loosening it:

- accumulate named packs from prior USER turns as the transcript is assembled,
  and pass that set alongside the question;
- treat "scope already established this conversation" as satisfying the
evidence requirement, so a follow-up does not have to re-cite anything;
- keep both guards intact — an answer naming a pack that was neither asked nor in
  the context is still refused, and a genuinely unscoped identity question with
  no context still abstains. Three tests: follow-up passes, cold question still
  abstains, different pack still refused.

### Do not judge quality from one run

An answer set can look like a capability gap when it is a tool-selection
accident. Measured here: the same question passed, failed, then passed across
three batches, because the model chose a different tool per turn. Score a
question **repeatedly** before concluding the engine regressed, and keep the
per-run tool/round counts in the harness output so the flapping is visible.

A harness that reuses one `user_id` across questions will also trip the per-user
burst limiter and report `rate_limited` as if it were an answer. Give each
question a distinct id.

## Evidence that the swap actually happened

- `systemctl is-active` and `is-enabled` for both units.
- `ps -o args= -p <pid>` showing the new binary path, not the old runtime.
- `READY as <botname> (<same bot id>)` — same identity, new engine.
- RSS for both processes, quoted per-process rather than summed.
- A scored question set with the median and p90, against the previous engine's
  numbers from the same harness.

## Latency floor

Once the deterministic front half is nanoseconds and the wiki search is
tens of microseconds, the remaining per-turn cost is the provider round-trip.
Say so plainly: "the ~2 s floor is the model call, not our code." Promising
sub-millisecond turns by writing more Rust is a false claim — that needs a
faster model, streaming, or answer caching.
