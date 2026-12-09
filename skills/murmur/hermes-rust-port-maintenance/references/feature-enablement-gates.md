# Verifying a feature is actually enabled, not just present

"The code exists" and "the feature is on" are different claims, and the gap between
them is where a status surface starts lying. A capability that is implemented,
wired, and configured can still be inert because nothing turns it on — and the
surface that reports it may claim it is running.

## Three separate questions, in order

Ask them in this order; each one can end the investigation.

1. **Is the default off, and is anything setting it on?** Read the field's declared
default from source, then search the deployment for what would override it. A
`#[serde(default)] bool` is `false`, and if nothing writes `true` the feature is
dead on arrival. Check both the config file *and* the unit's `ExecStart` — a flag
that forces the feature off is a second, independent reason it is off.
2. **Is there a path for an operator to turn it on?** A default that is off and a
CLI that can only force it *more* off means the only enablement path is hand-editing
YAML. That is a usability defect, not a feature.
3. **If it turns on, does it turn on *durably*?** The failure this catches is the
run-only enable flag.

## The run-only enable flag is a trap, not a convenience

Adding `--feature` opposite an existing `--no-feature` looks like the obvious fix and
silently ships a worse defect: the operator enables the feature for one process, and
the **next restart without the flag loses it** — with no error, no warning, and a
config file that still says nothing about it.

Before writing that flag, check whether the CLI has any config-write path at all.
Grep for `fn save`, `fn write_config`, `config_write`. **Zero hits means the flag is
run-only by construction**, and the honest options are:

| Option | Verdict |
|---|---|
| Run-only flag | **Rejected.** Silently non-durable across restarts. |
| Document the config key; add a doctor line that reports it | **Preferred.** Durable by construction, no new mutation surface, no new code path. |
| Flag that writes config | Largest option, and the only one that adds a *mutation* surface to a read-ish command. Its own item, gated on the config-write path existing. |

**Use the literal key the parser reads.** `feature.enabled` versus `feature_enabled`
is the exact thing that must not be guessed in documentation — read the struct field
and its serde attributes, and confirm behaviourally by writing that key and watching
the server accept it.

## A status surface that reports "enabled" without the backing is fail-open

This is the highest-severity shape here, because it defeats the audit that would have
caught it.

Observed shape: a scheduler resolved its durable log path through a function that
returned `Option`, and the `None` arm returned an **in-memory** scheduler. So a
deployment whose home/profile could not be resolved ran the feature with no durable
record at all — while reporting `enabled: true`. The entire property the feature
existed to provide (a slot fires once, even across a crash) evaporated silently, and
the status surface concealed it.

**A fallback that degrades the exact property being reported must fail loudly, not
degrade.** Replace the silent arm with an error that names what could not be
resolved and states that the feature refuses to start without its durability.

Do not over-apply this: distinguish the cases before "fixing" them. In the same file
a second `enabled_in_memory()` arm was **correct** — it belonged to the read-only
status command, which must not create a log file or its directory, and its doc
comment said so. Two call sites with the same fallback are not necessarily two
instances of the same defect; read what each caller is for.

**The doctor/status line must report durability, not just the flag.** A check that
prints "feature enabled" while the backing path is unresolvable is the same fail-open
wearing a label. It needs to resolve the backing path and report `fail` when it
cannot, saying plainly that the feature will refuse to start rather than run without
it.

## Prove enablement against a running binary, not the unit test

A unit test that constructs the scheduler/store/journal directly proves the algorithm.
It does **not** prove an operator can enable the feature, nor that the deployment
path wires it. Those are separate claims needing a separate probe.

Probe shape, with no credential and no authorisation (unlike a live-token gate):

1. disposable home directory, its own config file, loopback port;
2. launch the real binary with the feature enabled;
3. drive the feature through its real entry point (the HTTP route, not a struct);
4. observe the fire in the **durable artifact** — the JSONL record / log line — not
   in the absence of errors;
5. `kill -9` (never a graceful stop; a graceful shutdown flushes state the crash path
   would lose);
6. restart over the same artifact and assert the count for that slot is **still
exactly one**;
7. prove the loop is *live* rather than merely quiet by observing the **next** slot
   fire, and quote both slot identities.

Step 7 is the one that gets skipped and it is the one that distinguishes a durable
scheduler from a dead one. A probe that waits only long enough for the first slot
proves idempotency and nothing about liveness.

### Check the probe against the same rules as the product

The probe itself is code and has its own defects. Two that were caught only by
re-reading the probe rather than trusting its PASS:

- **It invoked the doctor subcommand without the `--config` it had just written**, so
  the check read the *default* home, found the feature off there, and reported
  "disabled" — a correct answer about the wrong file. A probe that does not pass its
  own fixture to every step is testing the host's default configuration.
- **The interval was long enough that the second slot never occurred**, so the liveness
  leg silently never ran. Compute the wait from the interval and a minimum the code
  enforces; do not guess.

A probe that returns PASS while a leg never executed is worse than no probe, because
its green result gets cited.
