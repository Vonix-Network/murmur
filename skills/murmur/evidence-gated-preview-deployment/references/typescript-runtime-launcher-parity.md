# TypeScript runtime launcher parity for preview releases

Use this when a preview release runs TypeScript source directly rather than serving a compiled server bundle.

## Failure shape

A build can succeed and the isolated smoke can appear healthy while the supervisor fails at startup because the smoke and service use different TypeScript launchers. Common mismatch:

- Node `--experimental-strip-types` rejects syntax that requires transformation, including TypeScript parameter properties.
- `tsx` transpiles those constructs and is already declared by the project.

Treat this as a runtime-contract mismatch, not as an application defect and not as evidence that the candidate cannot run.

## Required procedure

1. Read the preview unit's `ExecStart` and the project's declared start script before staging. The supervisor command is authoritative for runtime compatibility.
2. Run the isolated smoke with the **same executable and arguments** as the supervisor. A smoke using a different loader is not a valid activation gate.
3. If the smoke fails on unsupported TypeScript syntax, verify the project already declares a compatible launcher such as `tsx` in `package.json` and that its binary is present in the materialized release's dependency tree.
4. Re-run the isolated smoke with that launcher. Do not activate the symlink until it passes.
5. If the supervisor must change to use the compatible launcher, make the smallest unit change, run `systemctl --user daemon-reload`, restart only the preview unit, and verify the process command line, working directory, listener, health route, and stable restart count.
6. Record the launcher adjustment as part of the deployment evidence. The accepted source pin remains unchanged; the effect packet must identify the exact runtime adjustment.

## Candidate identity when the canonical repository lacks the accepted commit

If the accepted commit exists only in an exported bundle or review clone:

1. Import the exact commit into the canonical repository's object store with `git fetch --no-tags <bundle> <commit>`.
2. Verify the commit and tree IDs against the acceptance record.
3. Confirm the canonical worktree remains clean.
4. Build from an isolated worktree at the exact commit; never move the canonical branch or production pointer.

## Verification matrix

- isolated smoke uses the supervisor-equivalent launcher: PASS
- release manifest/checksums: PASS
- preview service active with a new PID and stable restart count: PASS
- process working directory resolves to the immutable release: PASS
- local health and root asset: PASS
- public health, root status, and hashed asset: PASS
- real browser render at a representative viewport: PASS
- production pointer and service identity unchanged: PASS

## Pitfalls

- Do not change the supervisor launcher and assume the application is fixed; prove the new command in isolation first.
- Do not treat a successful Vite build as a server-runtime gate.
- Do not let a failed smoke leave `current` pointing at the successor; activation must happen only after the smoke passes.
- Do not report the preview as deployed from a local health response alone; read back the public hostname and browser render.
