---
name: omp-coding-agent
description: Operate Oh My Pi (omp): model roles, providers, keys.
license: MIT
author: Oro
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/omp-coding-agent sha256:3616fedb279b9792; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Oh My Pi (omp) coding agent

## When to Use

Use when running, configuring or troubleshooting the `omp` CLI (Oh My Pi): model roles,
custom providers, API keys, profiles, or pointing it at a non-default gateway. Also use
when asked why an `omp` run used the wrong provider or model, and when omp has been handed
ownership of a repo and its output needs reviewing before anyone deploys it — that review
has its own failure modes, covered under "When omp owns the development" below.

OMP is a Bun-compiled binary. Its config is three separate files and they are easy to
confuse — get the layer right or an edit silently does nothing.

## The three config files, and which one answers a given question

| File | Holds | Mode |
|---|---|---|
| `~/.omp/agent/config.yml` | role defaults, settings, `modelRoles` | 600 |
| `~/.omp/agent/models.yml` | custom providers, their models, base URLs | 644 |
| `~/.omp/.env` | credential values, loaded by omp itself | **600** |

Profiles relocate all of it: `--profile <name>` (or `OMP_PROFILE`) moves the base to
`~/.omp/profiles/<name>/`. `PI_CONFIG_DIR` renames the config-root dir;
`PI_CODING_AGENT_DIR` overrides the agent dir outright.

**`providers` is the only root key `models.yml` consumes.** Unknown root keys are not
rejected — they simply do not configure anything, which is a silent no-op.

## Adding a provider (any of the three wires)

OMP has three wire protocols, and picking the wrong one often *succeeds at HTTP level while
silently degrading semantics* — so choose deliberately, never by what happens to answer.

| `api` value | Endpoint | Auth | Use for |
|---|---|---|---|
| `openai-completions` | `POST /v1/chat/completions` | `Authorization: Bearer` | Most gateways and proxies |
| `openai-responses` | `POST /v1/responses` | `Authorization: Bearer` | OpenAI-native reasoning families (GPT-6/5.x), where reasoning rides encrypted items |
| `anthropic-messages` | `POST /v1/messages` | `x-api-key` + `anthropic-version: 2023-06-01` | Claude ids |

Base URL is the API root without the trailing route (`https://host/v1`), not the full
endpoint. Do not append `/chat/completions`.

```yaml
providers:
  <id>:
    baseUrl: https://api.example.com/v1
    api: openai-completions
    apiKey: <ENV_VAR_NAME>        # a NAME, never the literal key
    authHeader: true
    models:
      - id: some-model-id         # must exist on the gateway's /v1/models
        name: Human Label
        api: openai-completions   # set per model too — see below
        reasoning: true
```

- **`apiKey` is an environment variable NAME.** OMP resolves it at request time. Inlining
the key puts a credential in a plaintext config copied between machines and pins one key
for every process.
- **Set `api` per model as well as per provider.** OMP dispatches on `model.api`, not
  `model.provider`; a model entry that omits it inherits nothing it can rely on.
- **Seed only ids the gateway actually serves.** Read `/v1/models` first — a declared id
  that does not exist fails at request time, not at load time.
- **Keep gateway-native id prefixes.** An aggregate gateway may require `org/model`
  (`zai-org/glm-5.3-flash`). Stripping the prefix returns a 404 that reads like a bad model
  rather than a bad id.
- **Set `reasoning: true` only where the gateway actually emits it, and check the field
  name.** Gateways differ: some send `reasoning_content`, others a plain `reasoning`. All
  are surfaced as thinking, so declaring `false` on a gateway that sends one discards text
  it is already paying to generate.

### One gateway, several wires — use separate provider entries

A single gateway can serve both a Responses route and a Messages route. Give each wire its
own provider id (e.g. `sevenapi` on `openai-responses`, `claude` on `anthropic-messages`)
rather than one provider with mixed models. A Claude id sent to a Responses route returns
200 and quietly loses the Messages-shaped reasoning and tool semantics, so the mistake is
invisible in the reply and only shows up as degraded behaviour later.

Before declaring a non-chat wire, prove the endpoint exists with one raw request — do not
assume a gateway that does chat also does Responses. See
`references/wire-verification.md` for the exact probes.

## Credentials: let omp load the file, do not export by hand

OMP eagerly loads four `.env` files before provider lookup, first **non-empty** source
winning:

```
1. <process env, highest>
2. <project>/.env
3. ~/.omp/agent/.env
4. ~/.omp/.env
```

So a key written to `~/.omp/.env` (mode 600) works with **no shell export and no profile
edit**. Verify with `env -u <VAR> omp ...` — if it still answers, the file is doing the work.

## Role defaults

```yaml
# ~/.omp/agent/config.yml
modelRoles:
  default: <id>/<model>     # every turn with no explicit --model
  smol:    <id>/<cheap>     # lightweight helpers
  slow:    <id>/<heavy>     # thorough analysis
  plan:    <id>/<heavy>     # architectural planning
```

Leave a role on its built-in entry when it names a capability the custom gateway does not
serve (a `web` role pointing at a search-capable model is the common one). Pointing it at
the gateway breaks that capability **silently**.

## Skills: omp's layout is not Hermes's, and translating it is mostly unmapped

omp skills live at `~/.omp/agent/skills/<name>/SKILL.md` (user) or `.omp/skills/`
(project). Discovery is **one level deep** — `skills/databases/postgres/SKILL.md` is not
found, so a Hermes `skills/<category>/<name>/` tree must be flattened on install.

- **`description` is the only field omp uses for matching.** `globs` and `alwaysApply`
  are accepted and ignored. Write the task verbs, objects, and boundary into it.
- **Every *visible* skill's description is injected into every session.** A 36-skill
  install costs ~9 KB of always-on context. Budget it.
- **`hide: true` is omp's implicit-invocation gate** — the equivalent of
  `agents/openai.yaml` → `policy.allow_implicit_invocation: false`, which omp never reads
  (those files are inert). A hidden skill still resolves by `skill://<name>` and by name
  in prose, which is exactly what a sibling-only helper needs.
- **`name:` in frontmatter overrides the directory name** as the invocation/matching id.
- **Two skills cannot share a name and omp does not merge them.** If a third-party suite
  ships a skill whose name collides with an existing one, rename the incoming directory
  *and* its `name:`, then rewrite referrers — a stale bare-name referrer silently loads
  the wrong skill. `--skills 'glob'` filters discovery for one run; `includeSkills`,
  `ignoredSkills`, and `customDirectories` are the persistent form.
- **Verify a skill install by making the model read it**, not by listing the directory:
  ask it to read `skill://<name>` and report a marker string. A file on disk proves
  nothing about discovery.

**pstack-specific trap:** its skills load siblings with "Call the Skill tool with `<name>`".
There is no `Skill` tool in omp, so the model substitutes a `skill://<name>` read — which
works, but only if the closure is installed. Compute that closure from the
`Skill tool with` regex **and** from `references/subagents/roles.json` (persona `skills`
arrays of the installed pstack-harness skill, not of this skill), because a persona
dependency can be invisible to a SKILL.md-only scan.

## A bare model id escapes to the built-in catalog — always qualify

This is the highest-cost trap. `--model gpt-5.1` where `gpt-5.1` exists in the bundled
catalog resolves to the **built-in `openai` provider**, not your gateway, and fails with
`No API key found for openai`.

It fails closed, so nothing dangerous happens — but it looks like a broken provider
configuration when the config is fine.

- **Always write `<provider-id>/<model-id>`**, in `modelRoles` and on every command line.
- An unqualified id that your gateway happens to serve will work *by luck*, because it is
  absent from the built-in catalog. That luck is not a guarantee; do not infer from it.

## Verify the route, not the reply

A reply proves the model answered, not which provider carried it. `--mode json` reports the
resolved triple in the assistant message:

```sh
omp -p --no-session --mode json --model <id>/<model> "say OK" \
  | grep -o '"provider":"[^"]*","model":"[^"]*"' | head -1
# expect: "provider":"<id>","model":"<model>"
```

**Do not use a native `delegate_task` child as proof of an OMP route.** Per-call provider/model
arguments can resolve through the parent's delegation backend instead of the requested OMP
provider, so the child may report a different model family before doing any work. When the owner
names an OMP provider or exact model, launch `omp` directly with a provider-qualified selector,
then require JSON metadata to match both provider and model before substantive work. For example,
this is the route-pinned Deploy DeepSeek probe:

```sh
omp -p --no-session --no-pty --no-rules --no-context-files --no-tools --mode json \
  --model deploy/deepseek-ai/deepseek-v4.1-flash-1017 --thinking max \
  'Reply exactly ROUTE_OK and include no other text.'
```

Accept the route only when the response contains the exact `provider: "deploy"`, exact model
`deepseek-ai/deepseek-v4.1-flash-1017`, and marker `ROUTE_OK`; a successful reply on its own
is not route evidence.

**Resolve owner-facing route labels against the live OMP registry before launch.** An owner may
name a backend label such as `deploy_openai` while the installed OMP registry exposes that
backend under a shorter provider id such as `deploy`. Inspect the actual configured provider
and exact model entry, run a provider-qualified JSON probe, and record the mapping in the pin
and report. Never invent an alias, silently fall back to another provider, or treat a model
name alone as proof of the requested route; if no exact registered mapping exists, stop with
`E-PROVIDER` or obtain an owner-approved same-contract fallback.

Gates worth running on a new provider config, in order:

1. **identity** — `--mode json` reports your provider id, not a built-in.
2. **default** — no `--model` flag resolves to the intended role default.
3. **tools** — a real file read in a scratch cwd (`echo x > probe.txt`, then "read probe.txt
   and reply with its contents"). Tool-call encoding is what gateways break most often, and
   a chat-only test passes right through it. **Run this per wire**: a gateway that encodes
   tool calls correctly on chat-completions does not necessarily do so on Responses or
   Messages, since those are separate code paths on the gateway side too.
4. **each declared model** — one cheap prompt per id, because a gateway can serve a name in
   `/v1/models` that its chat route rejects.
5. **the escape case** — take an id your gateway serves that ALSO exists in the bundled
   catalog (`gpt-5.1` is a reliable one) and confirm a **bare** invocation fails with
   `No API key found for openai` instead of silently answering from your gateway. That
   failure is the proof qualification is required. If it *answers*, an unqualified id is
   reaching your provider by luck, and the trap below is live in your config.

A working default proves the role resolves, not that every qualified id does: run gate 4 for
each id you declared, since a gateway can list a name its own chat route rejects.

## Model roles are not a routing policy

`modelRoles` selects a model; it does not add fallbacks, cost caps, or verifier
independence. Creating an `omp` route for worker or verifier duty still requires the
role/authority separation the delegation skills carry — a working provider proves
reachability, nothing about whether that task is appropriate for it.

## Bounded read-only review recipe

When OMP is used as an independent reviewer, pin the provider-qualified selector and keep the candidate frozen. Use a compact brief file that names the exact candidate commit, changed checks, secret-safe/read-only prohibition, and required verdict format:

```sh
omp -p --no-session --no-pty --no-rules --no-context-files \
  --model <provider>/<model> --thinking <level> \
  --cwd <candidate-root> --approval-mode=write @<review-brief>
```

Capture stdout to a unique evidence file. `--approval-mode=write` permits read-only inspection while requiring write approval; the brief must still explicitly forbid edits, commits, pushes, deployment, environment-file reads, secrets, and broad cache exploration. Run acceptance-critical shell/build commands parent-side as well: an unattended OMP sandbox may deny bash/eval approvals even under write mode, so record those checks as unavailable rather than inferring a candidate failure from the denial. If headless review must execute shell/tests, use a disposable isolated candidate and auto-approval only with the same hard no-write brief plus a post-run tree/artifact scan; never treat the reviewer's self-report of `files_edited_by_reviewer: NONE` as proof. Redirect compiler/interpreter outputs outside the candidate (especially Python `PYTHONPYCACHEPREFIX`) or invalidate the verdict on any generated file. Accept only a complete verdict naming the exact candidate and route. A process that exits without the required verdict is unavailable evidence, not acceptance.

When the owner says to monitor without imposing a time limit, omit `--max-time` and any external timeout, launch the review detached/background, and monitor the child process, transcript/output growth, candidate HEAD/status, and pinned hashes. Do not kill a live review solely because elapsed time is long, output is quiet, or the model is waiting on its provider; stop only on explicit owner direction, a confirmed orphan/no-child state, or a real safety condition. If the process exits or is interrupted without the required verdict, preserve its evidence, verify candidate immutability, classify the run as unavailable/BLOCKED, and retry only with a new evidence path and a corrected compact brief. Add a deadline only when the owner or route contract explicitly requires bounded wall time.


Handing a repo to omp means the parent's job changes from writing code to auditing a
candidate it did not produce. Three things break during that handover, and all three look
like success.

**A successor must inherit a pinned dirty candidate, not a remembered summary.** Before
launching it, prove the predecessor is quiescent with a command-specific process match
(excluding the inspection shell), capture `git status --porcelain=v1 --untracked-files=all`,
`HEAD`/tree identity, and hashes for owned dirty and untracked paths. Never reset, clean,
stash, or overwrite the candidate to make takeover easier. Give the successor absolute pin,
brief, log, and evidence paths and require it to inspect the actual bytes before repairing.
After a route or role change, preserve the bytes as a successor lineage but rerun every gate
affected by the repair; predecessor gates are not automatically transferable.

**Record first substantive OMP output, not only process liveness.** A live PID and an initial
`session` frame prove launch, not model execution. In `--mode json` output, capture the first
assistant `message_start` metadata (`provider`, `model`, `cwd`) and its first text/tool-call
turn; require the exact provider-qualified selector to match the pin before treating the handoff
as active. A controlled predecessor stop reported as `SIGTERM`/exit 143 is an interruption
classification, not a code-test failure; retain its partial transcript and derive failure only
from a completed deterministic gate. For an owner-authorized push, read back both local
`git rev-parse HEAD` and `git ls-remote --heads <remote> <branch>` and require exact equality.

**Find the tree it actually worked in before reviewing anything.** `omp --continue` works
in one directory, and it is not necessarily the tree the parent was using. A parent's
scratch worktree can be deleted or never touched while omp commits 40+ changes to the
canonical checkout. Enumerate real repos (`for d in <roots>/*; do [ -d "$d/.git" ] && ...`)
and read each one's branch, HEAD and commit count — then review the tree whose HEAD moved.
A `cd` into a path that no longer exists returns exit 126, which reads like a broken
toolchain rather than a moved tree.

**Gates green does not mean the candidate is acceptable.** omp will run the test suites and
report honestly; that certifies the tests it ran, not that it respected the constraints it
was given. Diff the *protected* files explicitly and read the DELETED lines:

```sh
git diff --numstat <handoff-commit>..HEAD -- <path/to/protected/surface>
git diff <handoff-commit>..HEAD -- <path/to/protected/surface> | grep -E '^-' | grep -vE '^---'
```

A large `+N −M` on a file the brief said must not change is a constraint violation even
when the application still runs and every gate passes. Report it as a decision for the
owner, not as a bug to silently revert.

**Ask before calling a protected-surface edit a violation.** A "preserve this surface"
constraint in a handoff usually means *preserve its behaviour and identity*, not *touch no
byte*. A diff against the preserved file that only ADDS a feature (a settings panel, an
env manager) can be entirely authorised while looking like a breach. State what changed and
ask; presenting it as a violation to be reverted wastes the owner's turn and, if they
approve it, makes your report the thing that was wrong.

**A timed-out build leaves a stale artifact, and deploying it ships unverified code.** A
release build that exceeds the tool timeout returns without producing the binary; the
previous artifact stays on disk with an old mtime. Compare the artifact to the commit you
just verified, not to the build command's apparent success:

```sh
ls -la --time-style=+%Y-%m-%d_%H:%M target/release/<bin>
git log -1 --format='%h %cd' --date=format:'%Y-%m-%d_%H:%M'
```

An artifact older than the verified commit means the tree passed and the binary predates
it. Rebuild in the background (`notify_on_complete`) rather than holding a foreground call
open, then re-verify the artifact hash before installing.

## Owner-directed implementation and review chains

When the owner specifies an ordered chain such as implement → worker self-review/polish →
commit/push → fresh Luna review → final Sol polish/review, preserve that order as separate
candidate states. Quiesce competing writers and capture the inherited dirty candidate before
handoff; run parent-owned gates on the exact worker candidate before treating its commit or
push as reviewable. Read back local `HEAD`, tree, clean/dirty status, and remote branch SHA;
a worker's push message or process exit is not enough.

Do not start the next reviewer until the preceding stage has produced an exact commit/tree,
complete evidence packet, and clean scope result. A material polish creates a successor pin
and invalidates prior review evidence. If the final reviewer edits the candidate, classify
that edit as a new implementation successor and rerun the required gates; its self-review is
not independent verification of its own changes. Keep Hermes acceptance separate from every
worker/reviewer verdict, and keep deployment, publication, messaging, and other effects out
of the chain unless separately authorized.

**Read the agent's commit subjects as a coverage map, not as a summary.** `git log --oneline
<handoff-commit>..HEAD` grouped by conventional-commit scope tells you which subsystems moved; a run
with 50 commits and none touching the area you asked about means the work went elsewhere.
That check is cheap and catches a misdirected run before you audit its details.

## Long-running full-port waves

Treat a request for a full port as a requirement-ledger workflow, not as permission to label the first bootstrap slice complete. Inventory the source-backed surfaces, partition them into disjoint vertical lanes, and keep a durable ledger mapping every surface to implementation, production wiring, focused tests, integration gates, and remaining blockers. A port is complete only when the ledger's required surfaces are translated, registered, integrated, and covered by fresh whole-project build/runtime gates; a worker report, a compiling leaf crate, or a partial Rust workspace is a candidate milestone only.

Verify the exact OMP route before the first wave with a provider-qualified selector and JSON identity output, for example:

```sh
omp -p --no-session --no-tools --mode json \
  --model g0i/deepseek-v4.1-flash --thinking high \
  "Reply exactly ROUTE_OK and include no other text."
```

Require the response metadata to name `provider=g0i`, `model=deepseek-v4.1-flash`, and the requested high reasoning setting before dispatching implementation. Use isolated git worktrees per writer, pin the common base commit, assign exact owned paths, forbid pushes/deploys, and create every brief/result directory before launch. Start the smallest viable cohort, then refill completed lanes with the next uncovered disjoint surface instead of duplicating active work.

For owner-directed monitoring, launch each long implementation as a tracked background process with a unique log and completion notification, omit artificial wall-clock limits unless the owner or lane contract supplies one, and preserve the process while it has a live model connection. A redirected print-mode worker may emit only `Working...` for most of its run; treat that as UI output, not progress evidence. Reconcile productivity from the actual worktree (new source paths, diff, commits, focused gate results), process liveness, and route metadata. An established TLS connection proves only that the model call is active; zero source delta after the lane's declared discovery budget is the signal to steer, narrow, or recover—not a reason to claim completion or kill a healthy request merely because its log is quiet.

When a lane completes, read back its branch, exact changed-path set, commit, tests, and blockers before scheduling its successor. Preserve partial candidates and failed transcripts, integrate only through a parent-owned three-way reconciliation, and rerun fresh workspace-wide gates after each material merge. Keep the monitor's role separate from implementation: do not silently patch a worker's tree while claiming monitoring, and do not let an early slice or an agent's `CANDIDATE_COMPLETE` token terminate a full-port ledger with uncovered surfaces.

## Hosting omp from a chat/HTTP sidecar (Discord, Slack, web)

Before writing any host, check the existing seam — OMP upstream already provides what most host ports assume they must build:

- **`omp --mode rpc`** is a newline-JSON protocol server on stdio (`docs/rpc.md`). `ready` frame → v1/v2 chunk negotiation → commands in, events out. Verify live before designing: `printf '%s\n' '{"id":"1","type":"get_state"}' | omp --mode rpc --no-session --no-ui`.
- **`open_session { sessionDir }`** binds a pre-spawned process to a *host-keyed conversation directory* — the runtime equivalent of `--session-dir <dir> --continue`. This is the chat-thread→session mapping, upstream, no patch. The Python SDK README already uses `open_session(".../thread-42")` as its example. Re-opening the same dir returns `resumed:true` with the same session id.
- **`packages/jarvis-voice`** in the fork is a working precedent: a Node sidecar driving an `omp --mode rpc` child with an allowlisted command surface.

**Do not put a chat gateway in an `ExtensionAPI` extension.** Extensions are session-scoped and in-process: they load on `session_start`, are torn down on `session_shutdown`, and the authoring docs warn that a raw timer throw crashes the whole session. A gateway must accept messages when no session exists and fan one message into a *new process per conversation* — the lifecycle is inverted. Forking `coding-agent` (571k lines) to host it is worse still.

When the host needs an exact behaviour port from another agent framework, **build a parity oracle instead of trusting a transcription**: a small script that imports the *real* source implementation and dumps JSON fixtures, plus a test asserting byte-identical output. Reading the algorithm and reimplementing it silently loses details (segment ordering, off-by-one reserves) that the oracle catches immediately. Keep the oracle scripts out of the runtime path — they are test oracles only.

Two build traps in this repo that cost time:

- **No root `node_modules` by default**, so `bun run check:types` is not runnable without a full install. A new package can still be gated on its own: install its dev deps with `bun add -d typescript @types/node bun-types` (bun honours the monorepo's `catalog:` protocol; **npm cannot** — `npm install` fails with `EUNSUPPORTEDPROTOCOL catalog:`). Bun hoists to the workspace root, so the binary is `<repo>/node_modules/.bin/tsc`, not the package's own.
- **`bun` may be absent while `node` exists.** A local bun can be installed into a scratch dir (`npm i bun@latest` then `node node_modules/bun/install.js`) without touching the repo or system; note the binary may be named `bun.exe` while being a Linux ELF. Symlink it onto PATH so nested `bun run` scripts resolve.
- After `bun add`, re-read `package.json`: bun rewrites versions to `catalog:` and can reformat the file. Confirm any `catalog:` key actually exists in the root `workspaces.catalog` or a clean install will break.
- `git checkout -- <sibling file>` after `bun install` — it can flip a package file's mode (644→755), which shows as a spurious modified file you must not commit.

## Pitfalls

- **A live `omp --continue` process is not evidence of active editing, and its absence is
  not evidence of completion.** The session process stays resident while idle, so
  `pgrep -af omp` answers "is omp running", never "is omp working". Decide from the tree
  instead: `git status --porcelain` (dirty = mid-edit), `git log -1 --format=%cd` against
  the clock, and `find . -path ./target -prune -o -newermt '-10 minutes' -type f -print`.
  A clean tree with a HEAD newer than the handoff is the actual completion signal; ask the
  owner to confirm rather than killing a session that may be mid-turn.
- **Zero CPU does not mean stalled, and dirty-file count does not mean progress.** A
  model-driven worker spends most of its wall clock waiting on the API, so `pcpu` reads 0%
  for minutes while it reads and plans — do not kill it on that basis, and do not report it
  as stuck. The inverse is the real hazard: a run that accumulates dozens of modified files
  and no commit has produced nothing reviewable, and one turn-limit away from losing all of
  it. Track commits as the progress signal and treat a large uncommitted diff as a warning,
  not an achievement.
- **Registering a module is not the same as it compiling.** A new source file that was never
  added to the module tree (`mod <name>;`) and never referenced is invisible to `cargo check`,
  so the crate reports **0 errors because nothing compiles the file**. A worker that creates a
  tool file and is cut off before wiring it leaves exactly this state. After any worker that
  claims it added a module, confirm it is reachable — grep the module declaration and the
  registry/catalogue registration, not just for the file on disk:
  ```sh
  grep -rn 'mod <name>;' crates/<crate>/src/lib.rs
  grep -rn '<name>' crates/<crate>/src/lib.rs crates/<crate>/src/catalog.rs
  ```
- **`--model` PERSISTS into `modelRoles.default`.** A run that names a model can rewrite
  your configured default, so the next bare invocation silently answers from a model you
  never chose. This is the highest-cost config trap here because the symptom appears later
  and looks like a broken config rather than a side effect. After any probe or ad-hoc run,
  re-read `modelRoles` in `config.yml` and restore the intended defaults; verify with a
  no-flag `--mode json` run that reports the provider/model you expect. Probe with
  `--no-session` to reduce incidental state, but do not rely on it to protect role config.
- **`web: web/parallel` failing** means the role names a product the gateway does not serve;
  restore its built-in entry rather than repointing it.
- **A source-dump error block** (`24xxx | ... const w = await Ce(...)`) above a real one-line
  message is Bun's bundled-source context; the actionable line is the `error:` beneath it.
  Read past the dump rather than trying to interpret it.
- **`--no-session`** for probe runs, so verification does not leave sessions behind.
- **`--cwd`** to keep tool tests out of the repo you are working in.
- Config edits need no restart — each `omp` invocation re-reads the files.
