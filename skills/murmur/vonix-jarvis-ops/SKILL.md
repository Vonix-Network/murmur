---
name: vonix-jarvis-ops
description: Use when operating Jarvis dashboard and voice integrations.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-jarvis-ops sha256:023ab27362ce2dd7; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Jarvis dashboard and voice operations

Jarvis is a Hermes dashboard plugin (`vonix-jarvis`), with a dashboard tab and a standalone page backed by the same assets. Treat retired standalone implementations as lineage, not a service to relaunch. Resolve live source and profile ownership instead of assuming historical Windows paths or a permanent `jarvis` profile.

## Owner workflow and scope

- When the owner requests **direct work / no orchestration**, use direct implementation tools rather than manager or implementation-worker fan-out. Keep applicable safety checks and the smallest necessary change set.
- Interpret **provider setup** as account/key/configuration work first. Load `voice-first-assistant-ui` and inspect native support before creating a custom adapter.
- Report concise, evidence-bounded status: **live / staged / unfinished / blocked / owner action**. Do not hide unwritten code behind a credential blocker or present a passing candidate as installed.
- Installing Jarvis in another profile means installing the requested component there, not replacing that profile's SOUL, memory or identity. Preserve the old profile and its data unless a separate migration is explicitly requested.
- Determine whether the request is install-only or a live front-door/profile cutover before changing the serving unit. A profile chooser, installed directory and actual serving profile are different facts.

## Inputs and preflight

1. Load `hermes-agent`, current dashboard documentation and live CLI help for the operations needed. Reopen project continuity and resolve one source lineage; inspect Git status before edits and preserve sibling work.
2. Resolve the target profile, its installed plugin directory, enablement, serving process and source copy. Inspect `plugin.yaml`, `__init__.py`, `dashboard/manifest.json` and backend entry before assuming what enablement does.
3. Inspect profile/config metadata through sanitized projections only: plugin/toolset names, auth/key-presence booleans, declared paths and file modes. Do not print `.env`, credential-bearing config, saved login contents or private session data.
4. Check the live listeners and named service first. On Linux the deployment may have a loopback dashboard behind a separate HTTPS service; load `references/lan-access-and-auth.md`. Do not launch a competing manual server on an occupied port.
5. Map the profile boundaries separately: installed plugin, `HERMES_HOME`, `JARVIS_PROFILE`/`PROFILE_NAME`, provider/config home, cache/data home, dashboard auth realm and the selected session's native owner. Test that they agree with the intended mode.
6. Before a profile cutover, verify that the target has an intended auth path. Do not copy a sibling's login or weaken the gate to make a new profile start. Keep the old working endpoint until the reviewed cutover is authorized.

Done when the source, target, serving/auth profile, allowed effects, rollback and named verification gates are explicit. No deployment, credential reset, provider activation or gateway restart is implied by inspection.

## Profile and tool isolation

- Do not hardcode a profile from an older installation. For explicit profile binding, derive the intended home or fail closed; unset/mismatched `JARVIS_PROFILE`, wrong `HERMES_HOME` and an out-of-profile `JARVIS_DATA_DIR` must not silently select old data.
- Test bindings with synthetic homes. Include shared/default `.env` and config decoys, not only the positive target; successful isolation means those decoys are not credential fallbacks. Do not copy `.cache`, sessions, provider keys or login state with the code.
- Distinguish full agent-plugin and dashboard-only modes. A full variant may register a `jarvis` toolset; a dashboard-only variant must declare/register none. Check native enablement behavior and actual platform toolsets rather than assuming enablement cannot widen Discord/gateway exposure. Also inventory mounted backend routes: zero tool registrations does not remove legacy fleet launches, desktop effects, skill mutation or unattended research APIs. Exclude unrequested effect routes and their runtime modules from the code allowlist.
- Keep fleet-worker routing separate from selected-session continuation. Inspect stored agent profiles and current fleet configuration; a selected existing session runs through its own native profile, not whichever profile the fleet uses by default.
- Inspect secondary-profile plugin-host transport and caller-identity forwarding before using it for native session RPC or long SSE/WebSocket streams. Discovery support or a generic authenticated flag is not proof that the required stream and verified principal survive that path.

## Native selected-session voice

- Use the supported native gateway owner for attachment and turn submission. `session.resume` mounts; `prompt.submit` admits a real turn. Preserve original profile policy, model, tools, queue, transcript persistence and authorization.
- Selection/listing must not submit work, seed a copied history, create a replacement conversation or move a shared global thread pointer. Store the target per browser tab and pin profile/session identifiers into each turn; reload and other tabs must not steal it.
- Forward the verified operator subject through the native client. Do not fall back to the dashboard process UID, a different profile, an implicit daemon start or Jarvis's fast brain when native authorization refuses.
- Keep HTTP operator-wide discovery separate from existing agent-tool allowlists. Browser input is a validated profile/id, never an arbitrary filesystem path. Default profile means the actual root home, not `profiles/default`.
- Reserve `profile` for Hermes core's plugin-host selection. Use a separate target parameter such as `sessionProfile` for session lists/previews and update frontend/backend together; otherwise selecting another session profile can move the request to a home where the plugin is absent before its handler runs. Exercise the real native request-scope seam with synthetic homes using `scripts/probe-profile-query-scope.py`; the invocation and limits are in `references/hermes-thread-mode.md`.
- Treat Discord delivery explicitly: viewer-submitted turns can flow through the original messaging adapter. Resolve whether replies should stay in voice or also reach the original conversation; do not assume native attach implies silent delivery.
- Correlate stream events with the exact admission and preserve explicit unknown outcomes after lost receipts/replay gaps. Do not resend accepted work automatically.
- Answer approval/clarify controls only against the current prompt id, kind and execution generation. Preserve native refusals for unavailable, unowned legacy or superseded sessions rather than bypassing them to claim literal 'any session'.
- Keep transcript storage uncapped according to the owner's requirement. Bound model context separately; UI previews may fold/page only with honest counts and a whole-transcript path. Never truncate the record to fit a prompt.
- Do not poll a materializing thread route or create conversations on open. App-owned new threads materialize on the first real turn; selected-session mounts do not mint ghost sessions.

Use `references/hermes-thread-mode.md` for native methods and the separately labeled legacy thread lane.

## Candidate implementation and tests

1. Edit source, not the installed plugin. Preserve dirty files, installed-only differences and runtime data; compare in both directions before a sync.
2. Keep imports free of scans, network requests and worker threads. Bootstrap expensive optional work on use. Keep stable persona/host notice separate from volatile state so cached history cannot override current host facts.
3. Use Jarvis-scoped transport helpers. `__jarvisFetch` already maps `/api/...` to the plugin prefix; do not double-prefix or patch global `fetch`/`EventSource`. Scope speech hooks to the active Jarvis view so unrelated dashboard text cannot enter cloud TTS. Keep browser STT helpers (`stt-whisper.js`, `whisper-worker.js`) strictly same-origin by encoding 16 kHz mono PCM WAV locally and using `/api/voice/status` and `/api/voice/stt`; never import runtime scripts or models from off-origin CDNs (`cdn.jsdelivr.net`) inside an authenticated, TLS-pinned console.
4. Route speech settings through the selected profile and a persistent per-request resolver. Keep API keys server-side, engine/model/voice settings separate, and fallback behavior visible. Default ElevenLabs TTS to `eleven_v4_turbo` in both the Jarvis UI catalog selector and the profile's native `tts.elevenlabs.model_id` config so neither path silently falls back to `eleven_multilingual_v2` at higher credit cost. When wrapping `window.speechSynthesis.speak` to intercept utterances for async HTTP TTS (`voice-engine.js`), bypass the browser `speechSynthesis.speaking` 900ms autoplay-unlock retry timer whenever cloud TTS is active — otherwise the timer fires while the HTTP MP3 fetch is still in flight and submits the utterance to ElevenLabs twice.
4a. Populate the Brain model selector (`#set-model`) from Hermes's native authenticated inventory (`hermes_cli.inventory.build_model_options_payload(load_picker_context())` with `default_model` fallback in `engine/hermes_models.py`, filtering out prohibited `routera*` providers) and persist selections through an operator-gated `POST /model` route backed by `_prepare_main_assignment` + `_apply_model_assignment_sync`; never leave `#set-model` disabled or parse only `models:` subblocks in `config.yaml`. Style `.jarvis-root .settings button` and `.btn-link` explicitly in `style.css` (`min-height: 40px`, visible border/background) because the dashboard CSS reset strips native button chrome outside `.toolbar` and `.sess`. Provider catalogs and paid generation are separate checks; use the provider-first workflow in `voice-first-assistant-ui`.
5. Change only spoken pronunciation in `engine/speech_text.py` and its browser mirror; preserve transcript names and fenced/inline command spans. Do not add phonetic substitutions without a demonstrated pronunciation need.
6. Prove handler behavior, host dispatch and actual user-path calls separately. Match the current registry's result contract; a handler JSON string is not a dict. Use synthetic homes/state and safe minimal arguments for tests, not live user sessions.
7. Exercise composer submission and actual changed paths, not just imports or `node --check`. Inspect both `dashboard/dist/index.js` (native SDK tab) and the standalone boot; comments claiming shared code are not proof. Reconcile every referenced script with the deployment allowlist, and mount the actual SDK entry in browser tests: standalone success can hide a broken dashboard tab. Run the browser at desktop/tablet/mobile/short sizes; assert composer/stage bounds and hit targets, CSS scoping, no console errors and no derived-path 404s.
8. Keep fixtures conspicuous and out of the deployment allowlist. Make the exact code/doc file list mechanical, with source/archive/file hash reconciliation, not an instruction to copy the entire plugin root.

Native/OS portability rules: use real host development roots, native executable paths and valid working directories; do not pass MSYS paths to a native interpreter. POSIX child-tree termination requires a child process group (`start_new_session=True`); a zombie PID is not a live worker. Inspect current launcher help rather than carrying flags from a retired runtime.

## Activation and read-back

- Pin the exact candidate/plan and retain required independent verification separately from owner effect authority. Keep credential, profile/auth and exposure changes explicit.
- Replace only authorized code/docs; never delete the installed root or overwrite `.cache`. Guard original hashes and unexpected pre-existing targets so rollback cannot overwrite sibling work.
- Static assets are read per request; Python routers/modules usually mount once. Reload only the named dashboard when required, after checking process ancestry and active children. Import the planned browser/deployment probe dependencies with its actual interpreter before stopping the serving process; syntax checks do not exercise lazy imports. Do not restart the gateway or your own parent as incidental activation.
- Match port owners by command line/PID, not image name, and verify the serving profile. Machine dashboard selection (`--open-profile` or a query selector) is not proof of a particular plugin host or backend identity.
- Compare served asset bytes to the exact source hashes. Confirm fresh serving identity, listener, normal TLS verification, auth-required state and unauthenticated denial; service-active or source-present alone is insufficient. When probing the live `/jarvis` tab via Chromium CDP (`Fetch.requestPaused`), allow both `/dashboard-plugins/<name>/` and profile-scoped `/dashboard-plugins/@<profile>/<name>/` asset paths (plus `/fonts/` and `/api/dashboard/themes`), drain incoming CDP events during DOM wait loops so paused requests never stall, navigate once before resizing viewports, and dispose the incognito context with `Target.disposeBrowserContext` (never `Browser.disposeBrowserContext`). On rollback of a newly created plugin directory, unlink generated `__pycache__/*.pyc` files before `rmdir()` so bytecode caches from the failed boot do not block a retry as a pre-existing target. Report HTTPS/login readiness separately from session-chooser, send/receive and voice readiness. If the owner still sees a defect, reconcile source → installed → served before suggesting a cache refresh; a staged fix is not a live fix.
- Verify live synthesis/playback only within its authorized scope. Synthetic provider/audio tests do not establish an authenticated physical-mic/Discord round trip; hand missing device trust, login and permission steps to the owner explicitly.
- End with cleanup of owned browser profiles, fixture servers, downloads and staging only after the live destination is proven. Retain source rollback, private live CA state and audit evidence deliberately; report removals and retained items.

## Fleet steering

When steering is requested, interrupt/continue by default unless queueing is explicit. Preserve all four properties: bump the run generation before termination; stop the owned process tree; continue the same native session with the owner steer; report real delivery rather than a queued-looking success. The killed generation's watcher must not overwrite its successor. Reconcile displayed worker state with live child ownership, activity and queue metadata; preserve unknown state after supervisor restart.

## Login and key recovery

- A saved login file's existence/mode is metadata, not proof its password is current. Give the owner its local path without reading, attaching or posting its contents.
- Resolve the actual auth profile before any reset. A selected management profile and the listener's login realm can differ.
- Use a reviewed, owner-approved local or masked secret-entry path for resets; do not invoke interactive `getpass` from a headless agent or open an editor window without a request. Confirm the helper's current target/options before use.
- Do not diagnose a failed provider catalog from an HTTP status alone or rotate a key as a first remedy. Use sanitized error categories and bounded rechecks; catalog success is not TTS entitlement or app activation.

## Report

Return the live endpoint/profile, installed versus staged state, exact candidate, passed gates, unresolved user-path checks, changed paths, cleanup and only necessary owner actions. Keep real blockers distinct from unimplemented work.

## On-demand references

| Need | Load |
|---|---|
| Python plugin modules, runtime lanes and native ownership | `references/architecture.md` |
| Profile/session continuation and legacy thread details | `references/hermes-thread-mode.md` |
| LAN HTTPS, auth realm, certificate trust and read-only probes | `references/lan-access-and-auth.md` |
| Source/installed/served and browser gates | `references/ui-pass-gating.md` |
| TTS behavior, wake word and report replay | `references/speech-voice.md` |
| Browser Whisper worker and STT behavior | `references/whisper-stt.md` |
| Local Whisper service and audio contract | `references/local-whisper-stt.md` |
| Local model-server transport verification | `references/local-model-server-contract.md` |
| Graph projections and filters | `references/graph-ui.md` |
| Symptoms and operational checks | `references/troubleshooting.md` |
| Read-only evidence-pack review when execution is unavailable | `references/review-without-shell.md` |
