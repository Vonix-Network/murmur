---
name: verified-command-procedures
description: Use for reusable commands and CLI how-tos. Verify first.
license: MIT
author: Hermes Agent
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/verified-command-procedures sha256:edd2c2f7262dbb17; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Verified command procedures

## When to Use

Use this skill whenever a reusable command, CLI invocation, API call, tool-selection recipe, operational how-to, or skill contains executable syntax. This applies to local work, delegated agents, profiles, production operations, development, Minecraft, and documentation.

## Use this skill when

## Core rule

Only document a command as canonical after it executes successfully in the live target environment with the intended inputs and permissions.

Unverified syntax MUST be labeled `UNVERIFIED` or omitted. Never infer flags, namespaces, IDs, paths, endpoints, or success markers from memory, similar tools, screenshots, or plausible examples.

## Workflow

1. Pin the exact target: tool/version, profile, provider or panel lane, project directory, OS/runtime, scope, and intended effect.
2. Inspect live help or schema: CLI help, MCP `list-tools`, API schema, repository source, or authoritative documentation.
3. Run a bounded read-only or no-op probe. Capture exact syntax, exit status, structured result, and route identity. Redact secrets.
4. Perform the real bounded action only when authorized.
5. Read back the authoritative effect. A zero exit code, acknowledgement, worker claim, or transport connection is not sufficient.
6. Record the verified recipe in the smallest relevant skill or reference.
7. If it later fails, diagnose drift and patch the skill immediately; replace stale syntax rather than adding guesses.

## Delegation rule

Workers may discover and test candidate procedures, but they do not accept them. The parent independently reproduces the command or reads back exact evidence before recording it as verified.

After a non-trivial workflow succeeds, the orchestrator SHOULD offer or create a compact skill/reference containing the verified procedure. Do not create skills for speculative or failed recipes.

## Failure rules

- **Never `rm -rf` the directory the shell is currently in — every later command in that
  session fails with `cd: <dir>: No such file or directory` and `exit 126`.** The shell keeps
  a deleted cwd, so even a command that starts with `cd /somewhere/else` cannot recover: the
  `cd` runs from a directory that no longer exists and the whole invocation aborts before
  reaching the work. The error names the *deleted* path, which reads like a typo rather than a
  wedged shell, and the `126` (not executable) misdirects further. `cd` out first, or delete
  from a different directory — `cd /tmp && rm -rf /tmp/x`, not `cd /tmp/x && ... && rm -rf /tmp/x`.
  When it has already happened, the recovery is a fresh shell: pass an explicit working
  directory on the next call rather than trying to `cd` your way out.
- **Never kill a process by matching a pattern that appears in your own command line.**
  `pkill -f firefox`, `pkill -f r55-gates.py`, `pkill -f "$MY_SCRIPT"` — the invoking shell's
  own command string contains the pattern, so `pkill` matches and terminates the very shell
  running it. Symptom: the tool call returns `exit -15 (SIGTERM)` and nothing you intended was
  killed. Resolve PIDs explicitly first — `pgrep -x <name>` matches the process name exactly and
  cannot match your shell, or read `ss -ltnp` for the listener and take the `pid=` value — then
  `kill <pid>`. Reserve `-f` for inspection (`pgrep -af`) where termination is not involved.
- **A wrapper binary that reports "Failed to launch <target> (os error 2)" means the target was not built yet — not that the build failed.** A crate declaring several `[[bin]]` targets may ship small launcher shims that `exec` the real binary: one review found three targets where two were 514 KB shims and the third was the 56 MB real artifact. Running a shim before the real binary links prints a failure that reads as a broken build, and running it *after* silently works — so the same command appears inconsistent across a session. Resolve which target is real before interpreting any output:

```bash
ls -l target/release/ | grep -E '<prefix>'      # sizes reveal the shims
[[bin]] blocks in <crate>/Cargo.toml            # which target is the entry point?
```

  Then exercise that exact binary, by path, and hash it (`sha256sum`) so the claim names the artifact. "`cargo build` passed" and "the shim exits non-zero" are both true statements about a build whose real binary has not linked yet.
- **A tool that reports "command not found" may simply not exist on this host — do not
  read it as a permission failure.** `xhost` is absent on some distros, and `xset` is missing
  from others while `xdotool` works, so a probe that fails on the missing binary looks like
  denied access. Before diagnosing denial, run one known-present tool against the same target;
  if it succeeds, the original failure was absence, not authorization. Report the actual
  mechanism rather than sending the owner to change permissions that were never the problem.
- **Empty output from a command nested inside `ssh '...'` is a quoting fault until proven otherwise — never read it as a negative result.** A pipeline that needs quotes inside the remote single-quoted string (e.g. `cut -d" " -f1`, `awk '{print $1}'`) loses or re-binds those quotes, the inner tool exits non-zero to stderr, and the line still prints with a bare label: `file_sha256=` looks like "there is no hash" when the command never ran. This is the dangerous shape because an empty value can be read as a real observation and reported onward. Guard by (a) preferring quote-light forms remotely — `sha256sum FILE | awk "{print \$1}"` inside a local-to-remote `awk`, or just let `sha256sum` print both fields and parse locally, and (b) treating any expected-but-empty field as a failure to re-run rather than a finding. When an emptiness matters, re-run it as a separate simple command and compare.
- **A verifier must distinguish "the check failed" from "the check did not execute."** Exit status, stderr, and a present-but-empty field are three different signals; collapsing them into one boolean is how a failed probe gets recorded as a passing result. Emit the observed value, not just a pass/fail label.
- A parse error means the command did not execute. Correct it from live help.
- A timeout, HTTP 5xx, missing tool, missing namespace, partial output, or ambiguous acknowledgement is not verification.
- If target route, profile, or effect is ambiguous, stop and resolve identity first.
- Do not substitute another provider, profile, panel, model, or endpoint without recording the contract-preserving change.
- Never call a how-to verified from a worker self-report or documentation example alone.

## Recipe format

```text
Status: VERIFIED | UNVERIFIED | BLOCKED
Target: <tool/profile/version/lane>
Command or call: <exact syntax, no secrets>
Inputs: <safe names and paths>
Observed result: <exit/status/structured marker>
Read-back: <independent authoritative evidence>
Failure/rollback: <what to do if it fails>
Last verified: <date or candidate identifier>
```

## Verification checklist

- [ ] target and route pinned;
- [ ] live syntax/schema inspected;
- [ ] bounded execution succeeded;
- [ ] result captured without secrets;
- [ ] independent read-back passed;
- [ ] scope and authority stayed within bounds;
- [ ] reusable procedure saved only after success;
- [ ] stale or failed alternatives labeled or removed.

## References

- `references/codex-cli-third-party-provider.md` — install the Codex CLI into a dedicated prefix,
  handle a blocked postinstall, configure a non-OpenAI provider in `~/.codex/config.toml`, the
  `wire_api = "chat"` rejection and its `responses` replacement, probing the Responses endpoint
  before dispatch, and the bounded read-only `codex exec` invocation.
- `references/populating-demo-data-via-api.md` — reverse-engineering a write endpoint from its
  request struct, handling write→approval→resolve flows, reading the decision vocabulary, and
  proving the object landed; use when a demo needs real data through the product's own API.

