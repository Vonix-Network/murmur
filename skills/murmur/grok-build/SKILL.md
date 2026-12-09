---
name: grok-build
description: Use when Hermes must run the authenticated Grok Build CLI as a bounded candidate worker for eligible non-sensitive substantive work; require live route proof, exact model identity, parent-owned gates, and independent verification.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/grok-build sha256:3e87efe4c47cda7e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Authenticated Grok Build candidate worker

## Canonical workspace gate

For Vonix work, the worker cwd must be the one pinned canonical project folder and its GitHub lineage. Home, Venary, and Social remain separate; never use a sibling clone or historical template as source. Record the exact branch/commit checkpoint before substantive work.

## Use this skill when

- Hermes has selected the authenticated Grok Build CLI for broad eligible non-sensitive candidate work or explicitly bounded sanitized R3 candidate work under an approved state owner;
- the work is substantive enough to justify an isolated worker but the brief excludes protected payloads, production effects, destructive actions, and effect authority.

## Do not use it when

- the task contains protected data, credentials, private sessions, billing, authentication boundaries, RLS/tenant isolation, production state, migration data, external writes, or ambiguous risk; classify and route through the approved higher-risk procedure first;
- Hermes needs an owner-facing conversation, independent verification, acceptance, or effect authority;
- the task is a small mechanical edit with an obvious deterministic check; use direct Hermes tools.

## Authority and route contract

- Grok Build is a candidate worker and advisory reviewer. It MAY implement, research, test, inspect, and review broad non-sensitive work or explicitly bounded sanitized R3 candidates under a state owner. It MUST NOT receive protected payloads, classify protected data, accept its own output, verify its own lineage, authorize effects, or become the Hermes face.
- The canonical worker route is the authenticated Grok Build CLI with an exact live model ID. **Resolve it from `grok models` every time and never copy a model version from this file**; catalogs and entitlements change. Never invent `grok-build` as a model ID.
- **`--effort` is independent of the model slug for Grok.** Unlike the Antigravity/Gemini CLI (where the tier is encoded in the slug and passing both is rejected), `grok -m grok-4.7 --effort xhigh` is valid. Pass the owner's requested tier explicitly rather than assuming the slug implies it.
- Direct Grok Build, Routera/G0I Grok, and native Hermes delegation are separate mechanisms. Routera/G0I Grok is NOT an automatic fallback. If direct Grok Build fails, use the approved same-contract Luna/native fallback or STOP. An owner-authorized Routera exception requires a new route pin, fresh proof, and explicit reporting as a different mechanism.
- No credential, protected payload, signed URL, private session content, or credential-bearing file may enter the brief, prompt, log, or result.
- Acceptance, publication, deployment, restart, messaging, billing, credentials, migration apply, DNS, destruction, and service retirement remain separately authorized effects.

## Preconditions

1. Inspect the dirty tree and preserve unrelated work.
2. Pin repository/workspace, base identity, owned paths, forbidden paths, risk/data class, authority, gates, artifact directory, and stop conditions.
3. Run `terminal(command="grok --version", workdir="<safe cwd>", timeout=60)`, `terminal(command="grok models", workdir="<safe cwd>", timeout=60)`, and `terminal(command="grok --help", workdir="<safe cwd>", timeout=60)`. Use only flags returned by the live help.
4. Run the bounded fixed-token auth probe from `references/headless-dispatch.md` using the exact model ID returned by `grok models`. Done only when the probe prints the required token and exits successfully. A catalog banner alone is not an auth blocker or proof. For a worker launch, pass `--reasoning-effort <value>` explicitly rather than inheriting a mutable default, then verify the requested value from `/proc/<pid>/cmdline` and the resolved config separately.

## Custom OpenAI-compatible endpoint setup

When the owner routes Grok through a gateway, configure a custom `[model.<alias>]` entry in `~/.grok/config.toml` with the gateway's exact `/v1` base URL, upstream `model` id, human-readable `name`, an `env_key` pointing to the key variable, and the correct `api_backend`. Keep the three identities distinct: the internal selector used by `-m`, the display/provider name shown in the picker, and the model id sent to the gateway.

Prefer `env_key` over inline `api_key`: the key stays outside TOML, prompts, logs, worker briefs, and transcripts. A config parse plus `grok models` listing proves only that the alias is recognized; it does not prove the key, endpoint, account entitlement, or a successful completion. A gateway may list a model in `/v1/models` and still reject it for the configured account group, so after the owner sets the environment variable, fetch the catalog, copy the exact model id, run a fixed-marker completion through the alias, and record the response's returned `model` field (the gateway may serve a build/alias different from the requested id). Keep the selector, picker/display name, and upstream model id distinct; if the owner must see the version in the picker, create a versioned selector and display label rather than relying on a provider name alone. An unauthenticated `401` is only evidence that the gateway enforces authentication, not that the configured model works.

Set the custom alias as `[models].default` only when the owner wants plain `grok` sessions routed there; otherwise leave the native default unchanged and select the alias explicitly with `-m`. Use `references/custom-endpoints.md` for the secret-safe setup and probe recipe.

## Owner route preference

When the owner explicitly requests direct Grok CLI execution or says not to use Hermes Delegation, keep implementation and any explicitly authorized read-only verifier in separate direct CLI processes. Do not fan out a Hermes child merely to pass context that Oro already owns. Preserve independent execution, exact candidate pinning, and parent-owned gates; this preference does not waive required verification.

## Choose the frontend for the work's lifecycle

- Continue authorized finishing work from preserved source and a supported session; do not restart product discovery after a recoverable launcher failure. Keep CLI implementation separate from the owner's conversation/reviewer role.
- Use file-backed headless mode for bounded assignments. Prefer `streaming-json` for incremental progress and `json` for the completed envelope.
- Use a resident owned PTY with a positional prompt for integration jobs with long background builds and follow-up turns. A headless background-drain deadline can stop those jobs after many successful tools; classify it as a frontend lifecycle failure, not provider quota, and preserve partial source before resuming the same session.
- Keep long workers detached without opening a desktop window. Do not invent token/time cutoffs when the owner removed them or stop a healthy run solely because reasoning or compilation is quiet.
- Verify actual tools, source changes and executed test logs. A PID, terminal repainting or growing log alone is not productive work; a resident worker may also stay alive after returning its candidate.

Load `references/headless-dispatch.md` for exact probes, resident continuation and lifecycle recovery.

## Headless permissions and output

Grok Build CLI in headless (`--prompt-file`) mode **cancels the turn as soon as the agent calls a tool** when `--permission-mode dontAsk` is set. The symptom is deceptive: the process exits `0` and `--output-format plain` writes only the opening narration (e.g. "I'll research X first, then write the assessment") — a few hundred bytes instead of the deliverable. Retrying, raising `--max-turns`, or rewording the brief does not fix it.

- Use `--permission-mode bypassPermissions` for headless batch workers.
- Prefer `--output-format json` over `plain` for deliverables: the envelope carries `stopReason` and `thought`, so a real completion (`end_turn`, full `text`) is distinguishable from a cancel (`cancelled`, narration-only). Confirming completion instead of guessing is the whole point.
- A short `text` with `stopReason: cancelled` is the permission-mode defect, not model incapacity, quota, or a bad prompt.

```bash
printf '%s\n' 'Write a 300-word explanation of <topic>. Output only the explanation.' > /tmp/p.txt
timeout 300 grok -m grok-4.6 --prompt-file /tmp/p.txt --permission-mode bypassPermissions \
  --no-subagents --disable-web-search --output-format json --cwd /tmp > /tmp/out.json 2>&1
python3 -c "import json;d=json.load(open('/tmp/out.json'));print(d['stopReason'],len(d['text']))"
```

Completion-buffered JSON can remain empty during productive execution. Use completion notifications and actual source/test evidence; make scoped status checks when requested, not repeated model-driven polling. Do not duplicate or terminate a healthy worker merely because its final envelope has not flushed.

## Monitoring: watch the CHILD process, not the launcher

`terminal(background=true)` on a `grok …` invocation returns the PID of the
`bash -lic` wrapper. **That wrapper's PID exits early or reports 0.0% CPU even while
Grok is working**, so gating liveness on it produces a false "WORKER DONE" and a
false "stalled" verdict in the same run.

Resolve the real process and judge liveness from BOTH of these:

```bash
# 1. the actual grok child (not the bash wrapper, not `timeout`)
pgrep -P <wrapper-pid> -a                        # fastest: the direct child of the launcher
ps -eo pid,ppid,etime,pcpu,args | grep '[g]rok -m' | cut -c1-140

# 2. session event throughput — the authoritative liveness signal
S=$(ls -t ~/.grok/sessions/*/*/events.jsonl | head -1)
awk -v c="$(date -u -d '60 seconds ago' +%FT%T)" -F'"ts":"' \
  '{split($2,a,"\""); if(a[1]>c) n++} END{print n+0" events in last 60s"}' "$S"
```

**`pgrep -P <wrapper>` is the cheapest correct answer** and the one to run first: the wrapper is a
`bash -lic` that execs `timeout` which execs `grok`, so the launcher's direct child is the real
work. Gating on the wrapper produces a false "stalled" verdict — this was reached twice in one
session before the pattern stuck, once on a headless Grok run and once on parallel GLM lanes.

When the child's CPU is low and you need to decide *waiting* versus *wedged*, two reads settle it
in one call each, without any waiting:

```bash
ss -tnp 2>/dev/null | grep -c "pid=<child>"   # ESTABLISHED TLS = it is awaiting remote inference
cat /proc/<child>/wchan                       # futex_do_wait / do_epoll_wait = blocked, not computing
```

A child holding live connections and sleeping on a futex while its session log advances is
healthy. A child with **zero connections and a frozen session event count** is wedged — that is
the state worth acting on.

A live worker shows a `grok` child at non-zero CPU and tens-to-hundreds of events per
minute. The session file also carries `tool_started`/`tool_completed` pairs — those,
not the wrapper PID, are the progress signal.

`result-final.json` and `stderr-final.log` are **0 bytes for the entire run** and stay
0 bytes if the process is killed; their emptiness means *nothing at all* about progress.
Never read an empty envelope as "finished" or "failed" — check the child process and
the session events, and only parse the envelope after the child has exited.

## Long autonomous run — what to expect and how to judge it

A broad "read everything and improve it" mandate runs for **an hour or more** and emits no
final envelope until it finishes. Two things follow.

- **A zero-byte `--output-format json` file during a productive run is normal.** Completion-
buffered JSON flushes at the end. Judge liveness from the session event log
(`~/.grok/sessions/<cwd-slug>/<id>/events.jsonl`, growing with `phase_changed` and
`ToolCallUpdate` entries) and from the tree changing, never from the envelope size. Do not
re-dispatch or kill because the output file is empty.
- **Watch the tree, not the clock.** `git status --short` and `git log --oneline` are the
real progress signal: file edits appear well before the first commit, and a worker that is
still only reading files after a long interval is thinking, not stuck.
- **Expect it to commit as it goes.** A run that lands several named commits (`Make wiki
search share one BM25 index`, `Abstain when a reply is not in the retrieved pages`) is
easy to verify per-commit; do that rather than diffing one giant blob at the end.
- **Confirm `stopReason: end_turn` and a non-trivial `text` length** before treating the
run as complete. A `cancelled` stopReason with narration-only text is the permission-mode
defect above, not a result.

### Judge its report by whether it withholds claims

The most useful signal in a long optimisation report is **which numbers it refuses to
assert**. A report that says "the before figure came from an earlier session whose host
load was not recorded, so the ratio is not a controlled A/B" is more trustworthy than one
with a clean table, because it distinguishes measurement from recollection.

- **Re-run the parent gates yourself regardless** — build, full test suite, clippy with
  `-D warnings`. Its own "tests pass" is a claim.
- **Re-run at least one of its benchmarks** on a quiet host. A worker measuring under load
  can report a real improvement as a regression or vice versa.
- **Verify each headline behavioural claim against the code**, and read the diff of the
  commit that claims it. A commit titled "abstain when a reply is not in the retrieved
  pages" is verifiable in one function read; do that before crediting it.
- **Hunt for the regression it did not measure.** An optimisation mandate that includes
  correctness work can trade quality for speed. Score the output against ground truth
  before and after; here the candidate was 4.5x faster and answered two fewer questions
  correctly, which only a separate quality harness surfaced.

## Workflow

1. Write a compact worker brief containing mission, allowed/forbidden paths, requirements, exact gates, output schema, budget, and effect prohibitions.
2. Dispatch through the verified direct CLI and appropriate frontend. Use the terminal tool's `background=true, notify=true` lifecycle; use an owned PTY supervisor for resident work. Do not substitute shell background wrappers or repeated model-driven polling.
3. Require a durable result with status `candidate_complete|blocked|needs_escalation|failed`, changed paths, candidate identity, evidence paths, assumptions, unresolved gaps, and `EFFECTS=NOT_PERFORMED` or exact authorized effect evidence.
4. After the completion notification, confirm quiescence, record `git rev-parse HEAD` and `git status --short`, and freeze the candidate pin. If the tree moves, invalidate previous gates and re-pin.
5. Read the actual log before trusting any result. Classify fast usage/argument exits as CLI parse failures, not code failures.
6. Re-run parent-owned deterministic gates against the frozen candidate: tests, build/package checks, runtime probes, artifact hashes, and forbidden-effect checks applicable to the brief.
7. Obtain one independent read-only verifier when the risk or acceptance contract requires it. The verifier must inspect the exact candidate digest and must not share the implementing lineage.
8. Record candidate status, Hermes acceptance, and owner effect authority as separate states.

## Stop conditions

STOP on failed route proof, protected-data ingress, unsupported flags, missing or partial result, scope drift, moving candidate, missing artifact, failed deterministic gate, verifier mismatch, provider failure, or ambiguous fallback authority. Do not silently substitute Routera/G0I Grok.

## Verification checklist

- [ ] Exact CLI version, model ID, workspace, route, and flags recorded.
- [ ] Fixed-token auth probe passed through the intended route.
- [ ] Prompt and logs are free of secrets and protected payloads.
- [ ] Worker result is durable, structured, and candidate-only.
- [ ] Candidate pin was recorded after worker quiescence.
- [ ] Parent gates passed against the exact pin.
- [ ] Required independent verifier is separate and candidate-bound.
- [ ] Acceptance and effects remain separate.

## On-demand references

| Need | Load |
|---|---|
| current CLI invocation and continuation | `skill_view(name='grok-build', file_path='references/headless-dispatch.md')` |
| common worker packet and lifecycle | `skill_view(name='agent-delegation')` |
| route proof and fallback boundaries | `skill_view(name='hermes-model-routing', file_path='references/substantive-route-probe-gates.md')` |
| candidate acceptance | `skill_view(name='candidate-acceptance-verification')` |
