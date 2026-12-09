# Live candidate closure and secret-safe probes

Use this reference when a curation review produces a manifest, backup, prompt-size report, or verifier result and the live library may have changed.

## Closure gates

1. Re-enumerate every live `SKILL.md` after edits.
2. Compare live paths against the manifest and backup with symmetric differences.
3. Recompute SHA-256 for every edited file; do not trust recorded hashes.
4. Detect unmanifested/new skills and count drift.
5. Parse frontmatter names and compare duplicate names, compatibility shims, and routing targets.
6. Compare filesystem results with the runtime skill catalog; identical counts do not prove identical membership or routing.
7. Reclassify exact local, exact cross-skill, placeholder, historical, and unavailable references.
8. Any post-report path, hash, reference, or catalog change makes the report stale. Issue a successor candidate and rerun the affected gates.

## Secret-safe probe rule

A helper that claims metadata-only behavior must not read raw credential-bearing URLs, environment values, credential stores, or token files merely to report status. Inspect intermediate variables and command arguments, not only output. A value hidden from logs is still a read.

Prefer owner-approved authenticated commands that return metadata directly. If repository identity is needed, use a remote-identity operation that rejects or strips userinfo before storing the URL; never retain a complete credential-bearing remote in a shell variable.

## Evidence wording

Report static prompt-size and index metrics as assembly evidence only. Do not infer provider token savings, cache savings, or billing impact without provider-side usage evidence.
