# Public-site freeze/replay notes

Use this replay pattern after the last source change and before exact Sol dispatch.

## Parent-owned sequence

1. Build in a writable disposable workspace when the source tree or verifier area is read-only. Keep source and generated output separate.
2. Serve the exact built candidate on a loopback port and perform a direct HTTP smoke check before browser QA.
3. Run the full route × viewport matrix against the actual served port. Do not leave a script pointed at an earlier port or stale URL; inspect one recorded `metrics.url` before trusting the result.
4. Persist the results JSON and screenshots in a durable writable evidence directory. Hash the JSON and each screenshot after the run.
5. Run the mobile-menu probe separately at 390px and 360px, checking conditional presence, fixed positioning, inert siblings, body lock, Escape close, and opener-focus restoration.
6. Freeze a successor pin containing the live source manifest, tracked diff, status path set, packet, QA JSON, screenshot directory/count, and all external hashes. Never edit a prior pin in place.
7. Read back the pin and re-check every referenced path/hash before dispatching Sol.

## Evidence pitfalls

- A QA script can complete with 116 records while its recorded URLs still point at an old server. `BASE` must be changed before execution, and the output must be discarded and regenerated after that correction.
- A copied QA artifact under `/dev/shm` is valid only when its hash/path is the one bound into the successor pin. A pin that references a missing or earlier artifact is stale even if its digest is internally correct.
- Expected disabled-route 404s are distinct from page errors, failed requests, and unexpected console errors. Record their route/status explicitly rather than claiming all responses are 200.
- `wait_until="networkidle"` can hang when intentionally unavailable API routes continue retrying or never settle. For a static/semantics matrix, `domcontentloaded` plus a bounded wait can be the safer deterministic gate; preserve separate API availability evidence.
- Static build success and a `Ready` line prove neither served candidate identity nor browser behavior. Bind the server's build/source path and run the fresh browser matrix.

## Owner-facing checkpoint

If the owner requests remaining work, current task, or ETA, stop here and report state before launching or polling another verifier. Resume only after the owner responds.
