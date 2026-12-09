# Agent reach, tools, and truthful self-description

How the agent's capabilities are wired in `crates/zion-tools` and
`crates/zion-server`, and the failure modes that make a capable agent announce
that it is crippled.

## The prompt is where capability lies come from

An operator reported *"it says it has no network and cannot open a browser"*. The
network claim was **in the system prompt**, written by the assistant as a
description of the sandbox: *"it does not open network sockets."* The model read its
own identity text and repeated it. A single `curl` through the real `exec` tool
returned live JSON — the capability had always been there.

Rules that follow from this:

- **Never state a capability limit in identity text from assumption.** Any sentence
  of the form "you cannot X" must be backed by a call that actually failed. Verify
  first, then write the limit — or write no limit.
- Put the positive statement in instead: which tool reaches the network, and that
  it has the same access the server process has (`curl`, `git`, `pip`, `npm` all
  work).
- Add an explicit anti-hunch rule to the identity: *never describe your own limits
  from a hunch — try it and report what happened.* Without it the model
  generalises from "assistant" priors rather than from its tool list.
- Prove the identity text is live by asking the deployed model to list its tools
  and state whether it can reach the web. A correct answer naming the real tools is
the evidence; a `SOUL.md` on disk is not.

## Reach is configuration, not a constant

`ToolContext` carries the deployment's reach. Three separate defects made an
"agent" into a viewer, and each looked like a deliberate design choice:

| Defect | Symptom | Fix |
|---|---|---|
| `ExecShell::cmd()` used unconditionally | every command fails on Linux: the program is `cmd.exe` | `ExecShell::detect()` picks `sh -c`, falls back to `cmd.exe` on Windows |
| `write_allowed: false` hardcoded in the context | `write_file` refuses no matter how the deployment is configured | read it from the runtime config |
| jail took exactly one root | the agent can never read outside its workspace | `roots: Vec<PathBuf>` resolved longest-match-first |

A placeholder with a comment like *"refuse until a later brief opts in"* is a
defect waiting to be reported by the owner. If the opt-in does not exist yet, the
capability does not exist — say so, do not ship a switch that is welded off.

### The env contract

| Variable | Default | Meaning |
|---|---|---|
| `ZION_WORKSPACE` | cwd | display root; where relative paths land |
| `ZION_ALLOWED_ROOTS` | empty → workspace only | comma-separated reachable directories |
| `ZION_WRITE_ALLOWED` | `false` | whether `write_file` may create or change |
| `ZION_SHELL_ALLOWED` | `true` | whether `exec` may run a command |
| `ZION_TOOLS_DENIED` | empty | tool names removed from the registry |

Boolean parsing: only `1/true/yes/on` (and their negatives) count; anything else
falls back to the default, so a typo disables a capability rather than enabling one.

### Multi-root resolution

`jail::resolve_in_roots(workspace, roots, requested)`:

- **Absolute** request → pick the *longest* root that prefixes it, then resolve
  inside that root only. Naming `/etc` beside `/` narrows; naming `/` is an explicit
  trust statement, not a bypass.
- Compare the **canonicalised request** against canonicalised roots.
  `std::env::temp_dir()` and other paths carry symlinked prefixes, so a raw
  `starts_with` fails on a path that is genuinely inside the root.
- **Relative** request → try each root in order, prefer one that exists on disk, so
  a system agent's workspace still wins for a plain filename.
- Traversal, symlink escape, reserved device names and credential-looking filenames
  stay refused at every scope — they are never a legitimate operation.
- `ToolContext::scope()` returns the explicit roots or `[workspace]`, never empty,
  so callers need no special case.

Prove both directions: the same absolute path must be **refused** by a single-root
context and **served** by a configured root. A test that only shows the wide case
passes for a jail that does not jail.

## Adding a tool: the count is derived, never repeated

The tool count appeared as a literal `4` in a doctor string, a
`registry_is_complete` guard and six assertions across four files, so adding a tool
broke tests in every one. Collapse it to one list:

```rust
const REQUIRED_TOOLS: [&str; N] = ["read_file", "write_file", "list_dir",
    "search", "web_fetch", "exec"];
```

Pin mandatory entries by **name**, not by count: a length check lets a substitution pass. For reported counts, trace the registry each surface actually uses. Startup, interactive, scheduled and session-bound registries can legitimately differ; compare exact member sets under the same build, scope and configuration before calling the UI wrong. Derive each displayed count from its own registry and identify any missing or extra member and its enablement condition.

Watch for assertions that merely *look like* the tool count — a harness component
list legitimately has its own size, and a blanket `s/, 4)/, 6)/` edit silently
breaks it. Read the surrounding context before replacing a numeral.

## Prove equivalence before dropping or adding a tool

1. Read the pinned upstream operation contract and the candidate's actual dispatch and binding path. Separate name presence, scoped registration, and behavior. List required operations and any owner-approved exclusions before classifying a gap.
2. For background jobs, start the exact binary on loopback with a disposable profile and workspace, no gateway or scheduler, and a scripted local provider at `ASTRON_BASE_URL`. Send separate `/v1/chat` turns with stable owner and foreign session IDs; capture tool results at the provider boundary instead of inferring them from the assistant's final wording. Hold one harmless job between two output markers, prove the owner reads the first on a later turn and then observes the second and exit status, and cancel a separate bounded job. Where supported, check foreign listing as well as status, output and cancellation. For each job-ID operation, compare the outward error code and body for a real foreign ID with those for an invented ID of the same valid shape, ignoring only request/turn metadata. Both must refuse *and* be indistinguishable: different `not found` text or fields disclose job existence even when output and cancellation stay protected.
3. Account separately for listing, bounded wait, paged output, retained results, gateway restart recovery, interactive stdin, notification delivery and explicitly authorized worker-to-parent handoff. In-memory state can prove later-turn access within one process, not recovery after a restart. Use an owned disposable server for any restart test, and do not infer stdin or streaming from a final stdout string.
4. Report the exact bind site and test or probe path beside each result. Keep unproved behavior open; reuse a proven mechanism or extend it for the approved gaps before proposing a duplicate tool.

## Two tools worth having beyond the filesystem built-ins

- **`search`** — walk a tree, return matching paths (`files` mode) or
  `path:line: text` (`content` mode). Skip `.git`, `node_modules`, `target` via the
  shared `is_skipped_dir`, skip files over a byte cap, and **never follow symlinks**:
  a tree walker that follows them escapes its own root.
- **`web_fetch`** — accept only `http://` and `https://`. `file://` and `data:` are
  how a fetch tool becomes a local file reader or a payload injector. Bound the
  response before it reaches the context, and strip markup including whole
  `<script>`/`<style>` blocks rather than just their tags.

Both run through `crate::runtime::block_on`, which is `spawn_blocking` — so a
`reqwest` **blocking** client is safe there and needs no ambient runtime. Do not
reach for an async client inside these sync-shaped tool bodies.

## Tool-crate plumbing gotchas

- `outcome::success(...)` already returns `Result<ToolResult, ToolDispatchError>`.
  Writing `Ok(success(...))` double-wraps and fails to typecheck.
- `failure(...)` takes **six** arguments including an explicit
  `ResultMetadata::default()`; `ResultMetadata` is imported from
  `zion_core::tool_contract`, not `crate::outcome` (which re-exports privately).
- `Arguments` has `optional_str` and `optional_i64`; `optional_bool` had to be added
  — accept real bools plus the strings `true`/`false`, and reject anything else
  rather than coercing.
- Registering a module needs **both** `mod x;` and `pub use x::XTool;`; adding only
  the `pub use` gives `unresolved import` with a helpful hint that reads like the
  file is missing.
- `ToolRegistry::remove(name)` is what makes `ZION_TOOLS_DENIED` real. Refuse before
  spawning, not after.

## Native connector migration

1. Trace the current model tool through registry, authorization, transport and response handling. Label the observed layer accurately: a Rust MCP client or a template pointing at a placeholder executable is not a native implementation of the remote service.
2. Capture sanitized current tool contracts before dispatch. Use `tool_describe` without invoking the production operations; batch at most ten names per call on the verified gateway and run independent batches together. Preserve identifiers, required fields, types, nullable fields and defaults. Enumerate separately configured aliases rather than assuming their tool surfaces match. Derive inventory totals from the captured definitions.
3. Separate input-contract evidence from unknown output semantics. Input schemas do not establish response shapes, resource URI catalogs, prompt contents or exact legacy-source parity. Resolve those from approved source/public documentation, or explicitly record the remaining parity gap; never invent an upstream catalog.
4. Pin a native implementation scope and the shared registration owner. Prefer direct Rust clients and reused connection pools over Python/Node subprocess bridges. Keep connector-specific endpoints and secret references separate, use the existing secret resolver and approval system, and prevent native/external registrations from silently shadowing one another.
5. Exercise the actual model-callable path against synthetic ephemeral HTTP peers. Cover disabled/missing configuration, cross-namespace isolation, denied/revoked authority, bounded reads/pagination, redirects and credential redaction. Signed downloads must not leak panel authorization headers or become arbitrary-URL fetches. Upload fixtures must test path/project allowlists, unchanged artifact bytes and dry-run/manual-release defaults without publishing.
6. Deliver exact tested shared-file hookup patches when registries/configuration belong to the integrator. A managed-scratch copy of the actual host can exercise those proposed hooks without mutating sibling sources; bind the tested overlay to hashes and still rerun after final integration. Standalone helper tests and path-included shims do not prove host wiring.
7. Report native implementation, synthetic integration, live-account validation and deployment separately. Porting code never authorizes production panel actions, credential copying, restarts or uploads.

## Local-overhead benchmarks

1. Define the boundary before optimizing. For the owner's nanosecond-overhead target, isolate descriptor lookup/name dispatch with borrowed or preparsed input; separately measure argument validation, fresh authorization/request preparation, response parsing/encoding and full invocation including fixture HTTP.
2. Benchmark optimized code from an exact source/build pin. Record compiler flags/toolchain, hardware, warmup, repetitions, payload sizes and a timer/empty-loop baseline. Use `black_box` and batched work to avoid constant folding and timer-dominated single-operation estimates.
3. Keep statistic semantics explicit. Percentiles across batch-average samples are not per-invocation tail percentiles. State the sampled unit and report the actual units; formatting a duration in nanoseconds does not establish nanosecond-scale execution.
4. Compare native and persistent MCP/stdio paths only with matched logical work, payload, validation and authorization. Label fixture transport and excluded setup costs. Never subtract a guessed network duration to manufacture a CPU-only result.
5. Remove avoidable per-call runtime/client creation, subprocess startup, profile/config disk loads and schema discovery. Do not cache approvals or mutable authorization in a way that misses revocation. Include denied paths and representative larger payloads, and report microsecond-or-higher costs honestly when observed.

These are measurement and completion requirements, not evidence that a newly dispatched port has already achieved the target.
