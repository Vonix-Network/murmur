# Jarvis UI gates: candidate → installed → served → user path

## When to Use

Use this reference for dashboard UI changes and profile cutovers. Discover the live OS, candidate root, installed root, serving/auth profile and exact URL first; historical platform paths and script counts are not defaults.

## 1. Bind the copies before editing

1. Call `search_files(pattern="plugin.yaml", target="files", path="<approved-source-root>", limit=20)` and read the selected plugin's marker, `__init__.py`, dashboard manifest and API entry with `read_file`.
2. Call `terminal(command="git status --short && git rev-parse HEAD", workdir="<candidate>", timeout=30)`.
3. Record the separate candidate, installed and served identities. Inspect only the named service/listener metadata and approved code; never dump environment, login files, session stores or credential-bearing config.

Done when every copy and its owner are explicit, dirty/sibling work is preserved, and the intended install-only versus front-door cutover is clear. A profile chooser does not establish the profile serving the plugin.

## 2. Close the runtime package and every entry point

Use `read_file` on `dashboard/dist/index.js`, `boot.js`, `app.html` and the manifest. Trace the native SDK component and standalone loader separately; a comment claiming shared code is not proof.

- Prefer one shared boot/controller rather than two script lists that can drift.
- Derive expected assets from the pinned runtime allowlist. Check every referenced script exists in that list and that dependent scripts load in order; a session picker must not run before its session-target helper.
- Do not require a universal script count or legacy fleet/palette/missions files. Intentionally excluded components are not missing deployment files.
- Reconcile Python imports against the packaged modules in a fresh synthetic process. Imports satisfied by the development checkout can hide missing release dependencies.
- Assert removed effect routes are absent, not merely that agent tool registration is empty. Dormant fleet or desktop APIs remain capabilities if mounted.
- Keep synthetic homes, credentials, metadata, audio and SDK shims conspicuous and outside the runtime allowlist.

Run syntax checks on each shipped script. Verified command forms include:

```text
terminal(command="node --check dashboard/dist/index.js", workdir="<candidate>", timeout=30)
terminal(command="node --check dashboard/dist/boot.js", workdir="<candidate>", timeout=30)
```

Use `search_files` to identify global `fetch`/`EventSource` assignments and double-prefixed API calls, then inspect their actual call paths. A blanket token match is not a defect by itself. Secret-shape scanners need a synthetic positive control before a zero-result claim.

Done when the exact package imports without checkout-only modules and all entry points reference only installed assets. Parsing is not a browser execution result.

## 3. Exercise both delivery surfaces

Use `search_files(pattern="*browser*", target="files", path="<candidate>/tests", limit=30)` and inspect the candidate's browser harness before running it with `terminal`. It must exercise the changed native SDK entry, not only a standalone fixture.

- Record whether the host is the real Hermes shell or an explicitly synthetic SDK shim.
- Exercise composer → production HTTP stream → native adapter, target restoration, profile switch and reload. Use synthetic sessions before deployment.
- Capture page exceptions and failed derived asset/API paths.
- Check the composer, stage and controls with `getBoundingClientRect()` at desktop, tablet, mobile and short heights. Document overflow alone can miss clipped children.
- Assert referenced assets loaded, target identifiers reached the intended native path, and another tab cannot steal the selection.
- For trusted-keyboard handlers, use browser/CDP input injection rather than a synthetic `KeyboardEvent` that the handler intentionally rejects.

A passing SDK shim proves that fixture path, not an authenticated production `/jarvis` mount. A mounted root or a health response does not prove send/receive, physical microphone capture or Discord delivery.

## 4. Prepare the bounded effect recipe

Complete candidate gates and the required pinned review, and retain separate named owner effect authority. Keep approval status, verifier status and activation status separate; a verifier failure is not a request for the owner to repeat an unchanged deployment approval.

- Produce an exact code/doc install manifest and compare original hashes before replacement. Do not recursively delete and copy whole source directories over unknown installed files.
- Preserve `.cache`, sessions, credentials and sibling changes. Exclude tests, evidence, probe helpers and fixture data from the installed package.
- For credential-bearing YAML, retain only allowed rollback fields. Record key presence separately from values so absent, null and empty lists restore distinctly. Edit existing ruamel sequences in place to preserve their comments. Never make a plaintext whole-config backup as a convenience.
- Check the exact probe interpreter and imports before the live stop. For a reviewed Chromium/CDP recipe using these dependencies, the demonstrated import probe is `terminal(command="python -c \"import cryptography; from websockets.sync.client import connect\"", workdir="<recipe-root>", timeout=30)`. Use the actual recipe's interpreter/dependencies, not this example blindly.
- Check the named dashboard's ancestry and active children; do not stop a parent, sibling or active unknown worker. Restart only the authorized dashboard when Python routers must remount.

Done when preimages, install allowlist, dependency checks, authority, rollback and read-back gates are explicit. If any check fails, leave the serving process unchanged and report the actual failed prerequisite.

## 5. Prove the live bytes before discussing cache

After authorized activation, retrieve the exact changed asset URLs through the intended authentication and normal TLS path. Compare complete SHA-256 values of candidate, installed and served bytes using a bounded programmatic probe; a login page with HTTP 200 is not an asset match. Check the response's final path as well as its status.

If the server still returns the old asset, fix installation/serving identity rather than asking the owner to hard-refresh. Only after served bytes match the accepted candidate is a cache refresh a relevant test. A frontend refresh cannot remount an old Python router.

## 6. Prove the requested feature, not merely the front door

Keep these milestones distinct:

- transport/auth: trusted TLS, intended auth realm, unauthenticated denial;
- rendering: real dashboard tab and standalone entry mount without asset/API failures;
- continuation: exact selected profile/session reaches its native owner;
- voice: capture, transcription, generation and playback each exercised within authority;
- delivery: original conversation messaging checked only when separately authorized.

Use fresh in-memory test authentication where the effect recipe permits it; do not read or post the saved password file. Prevent production browser probes from submitting turns, generating speech or opening private session lists unless those effects/data reads are in scope. Synthetic capture/audio does not establish a physical device result.

Report `transport/auth ready`, `candidate staged`, `feature verified` or `not exercised` precisely. Retain rollback/evidence; clean owned fixture servers, disposable browser profiles and staging only after their ownership and redundancy are proved.
