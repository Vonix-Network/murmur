# HUD interactive tooling: verified substrate

Before designing any mechanism that opens panels, changes settings, runs commands, or recalls memory in Zeon, check this file. Everything below was read from the actual source at a frozen candidate pin — it is the difference between extending a working contract and building a parallel one.

## The pane catalog is real — derive it, never invent it

`crates/zeon-server/assets/hud.html` already defines the panels. The dispatcher is `openPane(id)` (`hud.html:7012`), with `closePane`, `isOpen`, and an external entry point `window.ZeonShell.openPane` (`:6421`). Dock buttons (`:943-957`) and More-menu items (`data-open`) already call it; `menu-orb` explicitly calls `openPane('orb-picker')` (`:8578`).

Distinct `data-pane` values: `agents, approvals, audit, config, devices, diagnostics, graph, harness, integrations, lifecycle, memory, missions, models, orb-picker, panels, providers, runtime, sessions, settings, skills, tags, tools, training, vision, voice`.

Consequence: a "model can open any panel" feature is a server→client action plus a tool surface wrapped around the existing `openPane`/`closePane` contract. It is **not** new panel machinery. Building a second registry guarantees the UI and the tool surface drift apart.

## There is already an authenticated per-session channel — extend it

`sse.rs` implements Server-Sent Events and documents the decision: *WebSocket would need both re-implemented and would add a second auth path.* The client subscribes at `hud.html:8378`:

```js
sse = new EventSource('/api/sessions/stream?session_id=' + encodeURIComponent(sessionId));
```

The stream carries turn envelopes (`delta` / `done` / `failed` / `error`), not UI commands. Add a UI-action event kind to **this** channel; do not stand up a second transport with its own auth. Acknowledgement must return over an authenticated request — a query parameter is forgeable and cannot prove which tab executed the action.

## `presentation_action` is the working contract to copy

`crates/zeon-tools/src/presentation.rs` already implements the exact shape a UI action tool needs:

- `ACTION_TOOL = "presentation_action"`, `STATE_TOOL = "presentation_state"`.
- **Scope is bound at construction, never at call time.** The tool holds a `SceneKey` derived from the authenticated request; the model cannot name an owner, session, or scene id, so no argument shape reaches another owner's scene. An unscoped tool refuses every call rather than defaulting to something shared.
- **Closed vocabulary.** `PRESENTATION_VERBS` is exactly thirteen (`add_img, add_card, clear, reset, hand, give, yank, hover, scroll_note, widget, explode, assemble, present`), plus six shipped assets and four widget kinds. Unknown verbs, unknown argument keys, and unshipped assets are refused **before** the backend is touched.
- **Success is a state read-back, not an acknowledgement.** The action validates, applies, re-reads the scene, and returns what it read; an action that leaves the scene unchanged is reported as failure.
- Bounded inputs: label 80 / title 120 / body 600 / alt 160 / note 400 / ident 64 chars, `MAX_ARGUMENT_BYTES = 8 * 1024`.

These verbs are scene-oriented, so panel navigation, tab selection, scroll-to-section, focus and highlight are **new verbs under the same contract** — not a new contract.

## Terminal capability already exists as a module

`crates/zeon-tools/src/exec.rs` defines tool `"exec"` with cwd resolution, `jail::strip_verbatim`, `shell::configure_command`, and a timeout. Treat the gap as production wiring, capability gating, background/long-run tracking, cancellation, and real end-to-end proof — not a rewrite. Never present a module's presence or its unit tests as evidence that the tool executes in the running console.

## Memory recall is automatic today, and write is approval-gated

- `crates/zeon-server/src/service.rs:3058` calls `self.inner.memory.turn_context(message, at_s)` on every chat turn and prepends non-empty context plus skill text to the **user** message. `memory_state.rs:387` implements `turn_context`. This is per-turn injection; converting to demand-driven lookup means changing this call site, not just adding a tool.
- `crates/zeon-tools/src/memory.rs` is tool `"memory"` with `action` / `memory_id` arguments, and refuses writes with `memory changes require an approval queue and this front end has none bound` — memory mutation is approval-gated by design. Do not quietly relax that to make a lookup feature work.

## Model selection does not exist yet

`/api/models` returns exactly one id (`available = [current]`) and `ChatRequestBody` has no model field, so there is no per-session selection to persist, roll back, or switch. "Quick model switch" is new routing capability in the chat request path — plan and prove it as such, including that the change applies to the *next* turn rather than rerouting the in-flight one.

## The jail is a real policy, so a Jail Manager is a real pane

`allowed_roots` is not a UI concept bolted on afterwards — it is an editable setting with validation and an enforcement engine behind it:

- Declared in `settings.rs` `EDITABLE`, spec `SettingSpec { key: "allowed_roots", group: "workspace", kind: Text }`, hint "Comma-separated absolute paths the agent may touch." (`settings.rs:274`).
- Validation already exists and the UI must surface it rather than re-implement it: an empty entry is rejected ("remove the empty entry: every root must be a path") and every root must be absolute (`settings.rs:868`).
- Env fallback `ZEON_ALLOWED_ROOTS` (`config.rs:148`); a root of `/` means unrestricted (`config.rs:163`); empty roots fall back to workspace-only (`config.rs:180`).
- Enforcement is `crates/zeon-tools/src/jail.rs`: `resolve_in_roots` (longest matching root wins, so `/etc` beats `/`), `canonicalize_workspace`, `is_inside`, lexical rejection before any filesystem access, and `Resolved::open_read` using `openat2(RESOLVE_BENEATH)` beneath a workspace dir handle to close the check-then-open race.
- Consumers whose real behaviour the panel explains: `read_file`, `write_file`, `patch`, `search`, `exec` (cwd), `browser` (file access).
- Sibling policy settings in the same group: `write_allowed`, `shell_allowed`, `computer_use`, `tools_denied`. Changing a root must not appear to widen these.
- The console already serialises the value (`console.rs:547`, populated from runtime config at `:2150`), so the data is available without new plumbing.

The test that matters is **tester-versus-tool agreement**: a dry-run path tester must call the real resolver and return the same verdict the actual tools produce for the same path. A manager that disagrees with enforcement is worse than no manager. The tester is also a filesystem oracle, so confine and rate-limit its output rather than letting it probe arbitrary paths.
