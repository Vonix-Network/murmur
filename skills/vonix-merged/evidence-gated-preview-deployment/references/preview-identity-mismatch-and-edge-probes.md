# Preview identity mismatch and public-edge verification

Use this reference when an owner reports that a preview hostname shows the wrong release, or when a public-edge probe disagrees with origin/release evidence.

## Identity recovery sequence

1. Freeze closeout. Do not trust release directory names, build IDs, symlink targets, an earlier deployment report, or a successful service restart by themselves.
2. Compare the intended candidate's distinctive user-visible marker (title/hero/route text) against:
   - the pinned source/build;
   - a disposable candidate origin;
   - an origin request with the exact Host header;
   - the local TLS/vhost edge using `curl --resolve`;
   - the public HTTPS hostname;
   - a fresh desktop/mobile browser render.
3. If any layer disagrees, retain the currently served release for rollback, issue a successor pin for the intended candidate, and rerun parent gates plus independent verification before another cutover. Never switch to a nearby release merely because its name is similar.

## Reproducible standalone manifests

For each candidate root, use one declared recipe. The stable recipe used here is:

```text
For every regular file under the pinned root, sorted by POSIX relative path:
write `<sha256(file)>  <relative-path>\n` as UTF-8 bytes; SHA-256 the complete manifest bytes.
```

Record the canonical root, file count, manifest path, manifest digest, newline/encoding convention, and the exact `sha256sum -c` working directory. A filename-only digest is not equivalent to a content-line digest. The manifest must exist at the exact absolute path named by the pin before independent review; a missing packet path is a BLOCKED verdict.

For a materialized Next standalone release, independently verify `server.js`, `BUILD_ID`, `public`, `.next/static`, and the dependency tree using the intended service UID before switching `current`.

## Public-edge caveats

A no-user-agent HTTP client may receive a Cloudflare bot challenge (`403`, error 1010) even while browser-like curl and the real browser receive the intended page. Re-run with a normal browser User-Agent and separate local `--resolve`/origin probes. Do not treat a UA-specific edge challenge as an application artifact mismatch without the comparison matrix.

A strict preview CSP may block the Cloudflare Web Analytics beacon. Classify that known third-party console rejection separately from page errors and bad responses; do not weaken the preview CSP to silence it. The accepted edge report should include the raw browser result, the known-error count/pattern, unknown console errors, page errors, and bad responses.

## Evidence minimum

The final preview packet should contain:

- accepted pin and digest;
- source/build/manifest identity;
- origin, local-edge, and public marker comparisons;
- browser route/interaction results at required widths;
- public headers/containment probes;
- production isolation evidence;
- rollback release and config backups;
- explicit known edge notes and blockers.
