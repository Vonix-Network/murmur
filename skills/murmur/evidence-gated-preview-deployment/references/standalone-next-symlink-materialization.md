# Materializing a self-contained Next standalone preview

Use this reference when a candidate checkout has `dashboard/node_modules` or `.next/standalone/node_modules` as a symlink, especially when a service is protected from `/root` or another source tree.

## Why this is a gate

A standalone directory can look complete while its runtime dependency tree still points outside the candidate. Copying it with symlink dereferencing silently imports unpinned dependency files; preserving the symlink can make the release fail under `ProtectHome` or another service boundary. Neither is an exact, self-contained release.

## Procedure

1. Inspect symlink targets without reading protected values. Record only `is_symlink`, resolved path, and whether the target is inside the candidate root.
2. Create a disposable build workspace from the candidate source. Exclude generated output, `node_modules`, caches, and VCS metadata; preserve package manifests, lockfiles, source, config, and public assets.
3. Install the locked dependency tree in the disposable workspace:

```text
npm ci --ignore-scripts
```

Do not run an audit fix as part of preview staging. Record audit warnings as residuals; a dependency change requires a new candidate pin.

4. Build with live data configuration and no mock fallback:

```text
NEXT_PUBLIC_USE_MOCK=0 NEXT_TELEMETRY_DISABLED=1 npm run build
```

If the default build fails only because the original checkout crosses a filesystem/symlink boundary, do not weaken the release by copying the symlink. Repeat in the isolated workspace; the default compiler path should be the final artifact provenance.

5. Compare all non-generated, non-dependency source inputs in the isolated workspace against the pinned candidate by relative path, byte count, and SHA-256. A source mismatch creates a successor packet.
6. Generate a materialized artifact manifest covering `.next/standalone`, `.next/static`, and `public`. Record file count, total bytes, build ID, framework version, per-file SHA-256, and a canonical manifest digest. Require no symlinked runtime dependency paths.
7. Run a disposable local server from the materialized standalone tree. Check the root, representative application routes, build marker/title, and containment routes such as `/.env` and `/server.js` before proxy activation.
8. Stage the exact materialized tree, compare the staged file manifest to the artifact manifest, generate release checksums, and read them back after activation. Keep the old preview target for rollback.

## Failure handling

- A symlink target outside the candidate is an artifact-closure blocker, not permission to import the target silently.
- A successful local build from the original symlinked checkout is not proof of a deployable standalone artifact.
- A copied release with extra dereferenced files is not byte-equivalent to the declared artifact; discard that staging attempt and create a new artifact manifest/packet.
- Dependency audit warnings are evidence to report, not a reason to mutate the lockfile during deployment.
- Keep acceptance status separate: an owner-authorized preview may proceed with an explicit waiver, but the materialized artifact still requires exact identity, runtime, containment, edge, and rollback gates.
