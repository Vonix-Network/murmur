# File-backed wiki and local-media recipe

Use this reference when a Rust/Axum site renders a Markdown corpus and must enrich pages with external project artwork without making page requests depend on that provider.

## Candidate packet

Record:

- exact Git commit/tree and worktree;
- corpus root and renderer command;
- mount prefix and route list;
- changed files and generated files;
- cache directory, manifest path, and image-size/content-type limits;
- visual evidence paths and the exact tests/build commands;
- effects explicitly withheld.

Any renderer, manifest, generated artifact, or cache-content change creates a successor candidate and requires fresh gates.

## Provider-to-local cache recipe

1. Parse only explicit project metadata from corpus files. Prefer canonical provider URLs or stable project IDs; do not infer a project from display text alone.
2. Normalize supported provider paths and strip only harmless terminal punctuation from Markdown prose. Reject malformed or ambiguous identities instead of guessing.
3. Query the provider's metadata endpoint with an explicit `User-Agent` and JSON `Accept` header. Read the thumbnail URL from the response and preserve the provider's returned content type as metadata.
4. Download to a temporary file in the target cache filesystem, enforce a bounded byte limit while streaming, validate the image signature against the allowed PNG/JPEG/WebP set, then atomically rename into place.
5. Write or replace the manifest atomically. Store the normalized project identity, local filename, content type, byte size, source endpoint, and refresh result; never store credentials or provider responses wholesale.
6. Make refresh idempotent and observable: print discovered, fetched, reused, skipped, rejected, and failed counts. A successful command with zero discoveries is not icon coverage; it is a result to report.

## Runtime contract

- HTTP handlers read the validated manifest/cache only; they never call the provider.
- The asset route accepts a safe slug/key, rejects traversal and unknown entries, and returns the cached bytes with an explicit image content type.
- A missing, stale, malformed, oversized, or invalid image produces the no-art fallback and an operator-visible refresh/validation result, not a page-render failure.
- The default cache must be outside an ephemeral build directory. A production override must be explicit, persistent across release swaps, readable by the service account, and refreshed as a separate controlled operation.

## Verification matrix

| Gate | Required evidence |
|---|---|
| Discovery | Counts plus a sample of normalized identities; ambiguous URLs rejected |
| Cache safety | Signature, content type, size, traversal, atomic-write checks |
| Renderer | Full corpus load/render counts and zero unhandled page errors |
| Local-only media | Generated HTML contains no third-party image URLs; local asset paths resolve |
| Route | Home, hub, detail/article, asset, and intentional missing-path probes |
| Visual | Browser captures at desktop/mobile widths for every supported page archetype |
| Build | Locked package tests, API tests, formatter/diff checks, and exact release build |
| Deployment | Persistent cache path, service environment, active artifact hash, and public read-back; deployment remains separate authority |

## Corpus and visual pitfalls

- A shared renderer can apply a shell to every local page even when only a few screenshots were reviewed. Keep an explicit archetype matrix so visual claims do not exceed evidence.
- A `200` route, loaded stylesheet, or source-level class name does not prove the intended composition. Compare rendered browser captures to the pinned design baseline.
- Search, dense tables, long articles, category hubs, and mobile navigation often expose assumptions hidden by a polished homepage screenshot.
- Preserve original corpus wording and branding. Use a reference site's anatomy as design input, not its copy, logos, exact assets, or identity.
