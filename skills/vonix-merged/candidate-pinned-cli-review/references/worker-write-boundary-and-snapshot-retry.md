# Worker write-boundary and snapshot retry

Use this reference when a coding worker has a workspace-write contract but the target checkout is readable and not writable inside the worker sandbox.

## Why the distinction matters

A parent shell running as root can read or edit a checkout that the worker cannot mutate. The worker may see a different UID/GID mapping, and a checkout can therefore pass source inspection while failing directory creation, temporary-file replacement, or creation of a new allowlisted file. A fixed-marker route probe proves route reachability only; it does not prove workspace write authority.

Runner-local metadata directories such as `.agents` or `.codex` are not a general fix. If the repository root or target files are owned by another identity, creating those directories can succeed in the parent while the worker still cannot write the candidate.

## Build and dependency reachability is a separate preflight

Write authority does not imply build capability. A `workspace-write` sandbox typically allows file writes while **denying network access**, and a worker's Gradle/Maven/npm cache starts empty. A project that builds instantly in the parent shell can therefore fail in the worker before a single task runs — because a fresh cache must fetch dependencies the parent's warmed cache already holds.

**Prove the build from the worker's own clean environment before dispatch, not after.** Run the exact test/build command the worker will run, with the worker's Gradle/npm home, and require a real success marker. Dispatching first and diagnosing second spends the worker's whole budget on an environment it cannot fix itself.

Symptoms that are environment, not candidate defects (classify as `BLOCKED_WORKER_BUILD_ENV`, never as a source finding):

- a distribution/package download failing with a socket or permission error before any compilation;
- plugin or dependency resolution failing for a repository the parent reaches normally;
- "no cached version available for offline mode" on a tree the parent builds fine.

Fixes, in order of preference:

1. **Seed the toolchain distribution** into the worker's own home so the wrapper skips the download. **Verify the actual executable, not the containing directory** — a dist directory can exist and contain only a `.lck` and a partial `.part` file, which reads as "already fetched" while the wrapper still goes to the network. Confirm by executing `<dist>/bin/<tool> --version` and requiring a real version string.
2. **A read-only symlink to the parent's cache is not sufficient on its own — the toolchain needs to WRITE lock files into it.** A warmed cache can be many gigabytes, and a symlink from the worker's cache path to the parent's cache gives read-through *resolution* at zero disk cost; but the build tool creates lock files and metadata inside the same cache directory, so against a read-only source the build dies at a lock/`.part` write with a permission or read-only-filesystem error that looks nothing like a dependency problem. Either copy the cache (writable, when it fits) or give the worker a writable cache root seeded from the parent's. Proving the build offline from the parent shell does **not** validate this: the parent runs with write access the worker does not have, so a green parent-side run over a read-only-linked cache proves only that the *parent* can build. Reproduce the build as the **worker identity** (its own cache root, its own sandbox) before dispatch.
3. **Require the build to run offline** (`--offline` for Gradle) so a missing artifact fails loudly at preflight instead of silently timing out mid-dispatch.
4. If the sandbox cannot reach dependencies and neither seeding nor linking is possible, say so and obtain the network-access decision from the owner rather than dispatching a worker that is guaranteed to fail.

After any distribution or cache change, re-run the exact worker command to completion and record the observed test counts before dispatching. A preflight that only checks file presence is not proof the build runs.

**Classify a failed preflight as your own environment defect, not the worker's failure.** When a dispatched worker reports it could not build, do not immediately re-dispatch the same way: first reproduce the failure in the parent and fix the preflight. Two consecutive workers spent their whole budget on a cache arrangement the parent had already "verified" — the parent's verification was run with permissions the worker never had. The tell is a worker build error naming a lock file, `.part` file, or read-only filesystem while the parent's last local build succeeded.

## Preflight sequence

1. Freeze the canonical root, branch/HEAD, dirty status, allowlist, protected-data exclusions, and predecessor evidence.
2. Run the worker route probe with the exact model/provider/sandbox/cwd that the substantive worker will use.
3. Do not treat a text-only fixed marker as substantive workspace proof: run a second bounded startup probe through the exact worker invocation shape that forces one harmless command in the target workspace (for example, `pwd` or reading a known non-sensitive file). A bubblewrap/protected-`.git` preparation error before that command is a worker-startup blocker, not a source defect or acceptance result.
4. Inside that same sandbox, test a disposable directory create/remove and a temporary-file create/replace/remove under the intended candidate root. Do not use a source file for the probe and do not print environment or credential state.
4. Inspect the worker transcript banner for client, model, provider, sandbox, reasoning effort, and candidate root.
5. If directory or file replacement fails, classify the worker attempt as `BLOCKED_WORKER_SANDBOX_WRITE_DENIED`. Preserve the structured result/transcript and inspect the canonical status and required-file hashes before retrying.

## Safe fallback

Do not widen permissions on a live checkout merely to satisfy an external worker. Do not use broad `chmod`, `chown`, reset, stash, clean, or checkout operations to erase unrelated work.

Instead, build a fresh successor snapshot in a worker-writable temporary or dedicated candidate root:

- copy the current source needed for the assignment;
- exclude `.git` unless the worker explicitly needs a non-sensitive local identity;
- exclude `.env*`, secret stores, deployment material, user/player/tenant data, database files, runtime outputs, key/certificate classes, and dependency trees when they are not required;
- expose installed dependencies read-only only when local probes need them;
- set ownership/mode so the actual worker identity can write;
- preserve the canonical branch/HEAD and required baseline hashes as parent evidence;
- record the snapshot root, exclusions, and sensitive-file scan result.

A sanitized snapshot is a new candidate root and requires a successor pin/brief. Do not silently reuse the denied-root pin or overwrite its evidence. Run a fresh route probe against the snapshot and use unique worker output/transcript paths.

## Candidate closure

After the worker exits:

- validate the structured result and treat exit code alone as insufficient;
- enumerate the complete snapshot path set and reject non-allowlisted mutations;
- recompute required source/test/artifact hashes and compare to the final manifest;
- preserve generated runner metadata separately from candidate changes;
- run all parent deterministic gates against the exact snapshot;
- freeze a final candidate manifest/pin before independent read-only review;
- if accepted source must reach the dirty canonical tree, perform a deliberate three-way merge of only the allowlisted paths and rerun affected gates/review; never copy the snapshot wholesale.

## Cleanup

Once the worker is quiescent, remove only empty runner metadata directories created for the failed attempt. Keep blocked result/transcript evidence and the sanitized successor snapshot until the candidate lineage is closed. Never delete unrelated canonical dirty work as cleanup.
