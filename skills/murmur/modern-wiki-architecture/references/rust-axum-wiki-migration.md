# Rust/Axum wiki runtime migration

Use this when replacing a slow wiki/docs runtime inside an existing web application while preserving the approved visual surface, content rules, and adjacent knowledge-base performance.

## Procedure

1. **Pin the candidate and preserve the baseline.** Record the source tree, branch/worktree, approved UI artifact, canonical corpus path, current production hostname, and rollback vhost. Keep the old runtime serving until the new public path passes deterministic gates, independent review, and live verification. A backend rewrite is not permission to redesign the front end.

2. **Migrate canonical content, not the old runtime.** Copy Markdown sources, frontmatter, curation state, reports, changelog continuity, and approved assets from the canonical source. Reconcile counts before and after migration: total sources, published, draft/other, and below-floor pages. Keep thin pages as drafts; do not pad the published set to meet a target.

3. **Preserve the browser contract.** Read the approved CSS, JavaScript, rendered markup, and JSON field names before implementing handlers. Reproduce route shapes, category/type labels, search overlay behavior, Markdown/source endpoints, fonts, favicon, and image policy. Do not infer a visual match from source alone; render the real candidate.

4. **Build a bounded Rust surface.** Put parsing, validation, rendering, and search in a dedicated crate. Generate a sorted source manifest at build time and embed the immutable corpus when the requirement is a self-contained runtime. Use a process-local snapshot or cache for wiki pages; never acquire the KB database connection on the wiki request path. Keep Nyx/support search routes and performance measurements independent.

5. **Fail closed at load time.** Refuse startup on duplicate or missing slugs/titles, published pages below the body floor, published pages without summaries, forbidden domains or protected project identifiers, invalid image origins, or any other rule that could leak a draft or protected reference. Keep the no-AI-image rule enforced in the content/build gate, not only in prose guidance.

6. **Host-gate the shared application.** Route wiki HTML, search, source, assets, and category/type paths only for the allowlisted wiki hosts. Preserve the ordinary application fallback for other hosts. Add explicit negative tests for forbidden or legacy paths such as server listings, and ensure source/Markdown endpoints cannot bypass the host gate.

7. **Run deterministic gates in the worktree.** Use the repository's edition-aware formatter and then re-run `cargo fmt --all -- --check`; targeted `rustfmt` success is not the final formatting proof. Run the wiki crate tests, the full API test suite with no-fail-fast, API check, and API build. Run the corpus/content verifier separately and record exact command results.

8. **Exercise the real candidate process.** Boot the built binary on a dedicated local port with the intended Host header. Probe home, category/type listing, detail, search, search index, Markdown/source, assets, auth/session boundary, and negative routes. Inspect returned HTML for forbidden references, inline event/style/script violations under CSP, and the expected search overlay. Measure repeated search requests and verify the KB path separately.

9. **Expose an isolated preview only.** Stage the exact candidate in a candidate-specific loopback service and preview vhost. Add a unique provenance header or body marker, `noindex`/`noarchive`, and a rollback backup. Verify the advertised public URL from outside the process: candidate marker, title, representative listing/detail routes, referenced asset responses, and a fresh browser render. Capture home, listing, and detail screenshots from that public URL and send them with the link.

10. **Separate acceptance from effect authority.** Report the candidate path/digest, commands, live URL evidence, blockers, and effect boundary. A successful build, running service, source presence, preview screenshot, or HTTP 200 does not authorize production cutover. Obtain an independent read-only review and fresh live gates before proposing a switch; production remains untouched until separately authorized.

## Reusable pitfalls

- **Do not treat a familiar preview hostname as candidate identity.** A 200 page can still be the old build; require a candidate-only marker/header and representative route checks.
- **Do not use local service state as public-edge proof.** The shell may be on a different host or the proxy may reach another upstream; verify the advertised URL and its distinguishing bytes directly.
- **Do not claim deployment from compilation.** Source-present, compiled, process-running, vhost-routed, and browser-healthy are separate states; record evidence for each.
- **Do not let a shared Axum router bypass the wiki host boundary.** Generic catch-all routes can expose wiki pages or source on the wrong hostname unless every wiki handler checks the Host header.
- **Do not let the wiki share the KB request path for convenience.** A shared database pool, proxy, or aggregation layer couples page traffic to support search and makes the performance claim untestable.
- **Do not use screenshot absence as a content assertion.** Screenshots judge appearance; served HTML/DOM and route probes prove presence, absence, and negative behavior.
- **Do not silently implement authoring writes while porting reads.** Keep a read-only candidate until the login, permissions, image approval, and persistence boundaries have their own gates.
- **Do not stop at targeted formatter output.** Workspace formatting can fail on another member or edition; always finish with the repository-wide check after any manual formatter invocation.
