# Zeon suite design and worker recovery

## Owner product requirements
- Treat OkyAI's overall dashboard UI (https://okyai.mantrakshdevs.com/chatbot is an entry point, not the limit) as the primary main-app reference. Agent Zero is secondary. Apply the visual language across the entire suite, not just chat or accent colors.
- Keep two distinct surfaces: `/` is the regular agentic app; `/hud` is the original voice HUD. Never apply dashboard chrome or the app-frame-only rule to `/hud`. Preserve its transparent, zero-background nav bar.
- Deliver real backend-powered IDE, Notes, Documents, Sheets, Slides and agent-workspace workflows. A local-only prototype is not the production deliverable; removing a prototype label does not close missing persistence or execution.
- Office must be a **suite**, not stubs: inspect GenOffice and relevant ArtCraft apps as UI and capability references; require real `.docx`/`.xlsx`/`.pptx` workflows and PDF, with format fidelity and unsupported features explicitly tested.
- For creative editing, separately deliver native desktop and a WebUI built from scratch; assess a PhotoCraft-based native fork and possible shared Rust engine without assuming integration or readiness. Preserve licensing and branding boundaries.

## The suite is JSON-native: real file formats are a separate engine, not a UI task

Before promising Office capability, know what exists. Zeon's documents, sheets and decks live in
internal JSON stores with revision CAS. `grep` the manifests for `zip`, `quick-xml`, `docx`,
`calamine`, `rust_xlsxwriter`, `lopdf` — historically **zero hits**, meaning the suite cannot open
or save a real Office file at all. That is the difference between "office tools" and an office
suite, and it is an engine problem, not a rendering problem. Do not brief a UI lane to "add
formatting" on top of stores that cannot round-trip a real file.

**Do not port the reference.** GenOffice is Electron + TypeScript (~94k lines across
`docx-engine`, `pptx-engine`, `xlsx-gateway`, `zip-gate`, `font-metrics`) built for a bundler.
Zeon is Rust/Axum serving CSP-locked vanilla JS (`script-src 'self'`, no inline script, no CDN,
no bundler). Lifting that stack into the browser breaks the security posture and the build.

**Evaluate format-engine choices separately from the owner's from-scratch WebUI direction.** GenOffice's headless CLI has been exercised on sample `.docx`, `.xlsx` and `.pptx` files, but adopting its Node runtime is an architectural and licensing choice, not proof of full fidelity. Compare that candidate with a native Rust implementation against the current owner direction, exact-file round trips and preservation requirements; never silently substitute a vendored engine for a requested from-scratch implementation. See `references/genoffice-engine-vendoring.md` for the bounded prototype and its limitations.

If the owner insists on a pure-Rust stack, the native path below is the shape. Verified-reachable
crates for the OOXML/PDF layer (confirm current versions before pinning):

| Format | Read | Write |
|---|---|---|
| `.xlsx` | `calamine` | `rust_xlsxwriter` |
| `.docx` | `zip` + `quick-xml` | `docx-rs` or `zip` + `quick-xml` |
| `.pptx` | `zip` + `quick-xml` | `zip` + `quick-xml` |
| `.pdf` | `lopdf` | `printpdf` |

Shape it as its own library crate (e.g. `crates/zeon-ooxml`) with read/write pairs and round-trip
tests, then add import/export routes over the existing stores — an import creates a new document
and must not overwrite; an export must not mutate; existing revision CAS and auth stay untouched.

Hard requirements for that lane:
- **Cap decompression.** `zip` bombs are a real attack: cap uncompressed size and entry count,
  and reject malformed input with a typed error rather than panicking.
- **Refuse, do not buffer.** A 200 MB upload is refused at the cap, never read into memory.
- **No dead controls.** A formatting button that cannot be honoured on export must be absent or
  visibly disabled with the limitation stated — never present and silently inert.
- **Write the artifacts out.** Emit one real `.docx`/`.xlsx`/`.pptx` into the report folder so the
  parent can verify with an independent tool (`unzip -l`, `file`) instead of trusting the writer.

Honest scoping: GenOffice-class parity (PDFium in-place PDF edit, OCR, pivot tables, tracked
changes, mail merge, 3D models) is a multi-month product. Ship working formats with truthful
UI first; say plainly which capabilities are not there.

## Owner UI completeness bar
- Real capability means: editable in place inside the main app, wired to a real route, showing
  real server responses and real errors. A panel that links out to another page for the actual
  editing, or that only renders read-only readouts, does not satisfy "fully functioning".
- Session management is part of the suite, not a nice-to-have: a list, resume from transcript,
  rename, pin, tags, delete-with-confirmation and a filter — all on the conversation surface.
  A dead indicator chip plus a "New chat" button is not session management.
- When the owner says a region is missing, grep the surface file for the ids AND for handlers on
  them before replying. Markup without a listener is an unimplemented control.

## Observed CLI recovery pitfalls
- Verify the active gateway wrapper, not only `hermes --help`: `--no-restore-cwd` was rejected; `--in <directory>` was accepted.
- Gateway resume pins its launch provider/model. Passing different route overrides with `--resume` was rejected before inference. For a provider change, launch a fresh session against the preserved isolated candidate and carry a source-bound handoff; do not imply an in-flight context migration.
- A CLI wrapper can exit 0 with `empty_response_exhausted` and a 'No reply' message. Inspect final content, usage disposition, source changes and tests; wrapper exit is not completion.
- Empty stdout can coexist with extensive tool activity. Check exact session transcript/tool events and candidate diffs before diagnosing a hang. Conversely, tool activity without source edits is not implementation progress.
- Stopping CLI process trees does not prove gateway execution or queued admissions were cancelled. Verify quiescence before reusing a writable root. When cancellation is uncertain, use a separate successor tree and explicitly retain the unresolved queue risk.
- Prove steering delivery by finding the exact correction in the receiving session transcript. A file containing the correction or a queued admission is not delivery evidence.
- Deploy catalog model IDs observed: `zai-org/glm-5.3-flash` and `deepseek-ai/deepseek-v4.1-flash-1017`; bare `deepseek-v4.1-flash` was rejected there. Re-query catalog and probe current entitlement before reuse. G0I's separately observed ID was `deepseek-v4.1-flash`.
- A provider's organization-paused HTTP 405 was mislabeled 'malformed request' by the wrapper. Read the underlying provider response; do not diagnose account suspension as a source defect or retry endlessly.
- A rejected merge file can remain after its functional hunks were manually integrated with different shortcuts. Compare current source semantics before blindly applying it or reporting its changes missing.
- **Run parallel lanes in separate clones.** Two workers on one tree collide silently. Clone the candidate (`git clone file://<path>`) into a per-lane root with its own `CARGO_TARGET_DIR` and a short `TMPDIR`, and give each a `flock`-guarded launcher that refuses to start if a matching provider-bearing process already has that cwd.
- **A long build launched in the foreground of a tool call dies with the gateway.** Builds of several minutes get promoted to background processes and then killed when the gateway restarts, leaving a truncated `target/` and no binary. Launch long compiles with a completion notification and re-check the artifact path afterwards; do not infer success from having issued the command.
- **Verify a worker's claims against `git log` and the test binary, not its report prose.** A well-written `report/*.md` can describe work that is committed and real, or work that is planned — the discriminator is `git log <base>..HEAD` plus an actual gate run. Run the gate yourself with the flag the tests need: `#[ignore]`d gates silently pass as "0 passed" until you add `--include-ignored` and the env var that enables them.
