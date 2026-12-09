# Source-root and release-lineage reference

Use this reference when an agent may have edited or deployed the wrong checkout, especially when an original repository, isolated candidate, build directory, and live release all exist at once.

## Evidence matrix

| Boundary | Required read-back | What it proves | What it does not prove |
|---|---|---|---|
| Original/canonical root | absolute path, `git status --short --untracked-files=all`, `HEAD`, `HEAD^{tree}`, dirty-path hashes, mtimes | whether the original tree was edited and what remains dirty | that it was deployed |
| Candidate root | absolute path, pin, base HEAD/tree, complete status/path manifest, per-file hashes | exact candidate scope and inherited paths | that a worker used only this root unless the worker command is also recorded |
| Build workspace | absolute path, source-root binding, lockfile/dependency identity, build ID, artifact manifest | which build produced the artifact | that the artifact was staged or activated |
| Staged release | release path, complete checksums, metadata, owner/mode | exact copied artifact | that the service points at it |
| Active symlink/service | `readlink -f current`, unit `ExecStart`, working directory, PID/start time, journal | what runtime was activated | that the public edge serves that runtime |
| Public edge | certificate-verified route/marker/header/body evidence | what users can reach | source identity without the upstream chain |

## Safe reconstruction sequence

1. Freeze the incident as read-only. Do not reset, clean, restart, repoint, or delete releases while attribution is unresolved.
2. Capture canonical-root and candidate-root identity separately. Use per-file hashes for dirty/inherited paths; do not rely on a shared commit ID.
3. Read the worker command/session record. Verify the actual `cwd`, editing permissions, task pin, and allowed paths. A prompt saying “candidate-only” is not evidence if `cwd` names the original root.
4. Read build and release records. Require `source_root`, `build_root`, candidate/pin digest, artifact manifest, release path, and activation command. If any link is absent, mark only that lineage boundary `UNVERIFIABLE`.
5. Read `current` symlinks and service units. Match the release path to the service executable and working directory; then match the PID/start time to journal activation.
6. Compare the public edge with candidate-specific markers and headers. HTTP 200, health, process exit, or a release name alone is insufficient.
7. Report separately: original mutation, candidate creation, artifact build, release staging, activation, public exposure, exact-content uncertainty, and owner-authorized next effects.

## Incident pattern captured from Tectonic

A website-polish worker was launched in the original checkout with an editable `cwd`. The original tree later contained two dirty dashboard files. A subsequent deployment command copied the original checkout's dashboard build into a release named for website polish and switched the dashboard `current` symlink. The later ground-up rebuild used a separate public-rebuild tree, and the later successor-3 preview used a separate isolated candidate/build workspace.

The key lesson is not the project names: **a worker pin, build root, release label, and current symlink must all independently identify the same candidate**. When the older release has no source manifest, the path-level deployment mistake can be proven while exact file-level content lineage remains unverified.

## Minimal sanitized evidence fields

```text
original_root: <absolute path>
original_head/tree: <hash>/<hash>
original_dirty_paths: <paths + hashes>
candidate_root/pin: <absolute path>/<id + digest>
candidate_base_head/tree: <hash>/<hash>
worker_cwd/edit_mode: <path>/<mode>
build_root/build_id: <path>/<id>
source_manifest: <path + digest | missing>
staged_release: <path + digest>
active_current: <resolved path>
service_exec/pid/start: <sanitized values>
public_edge: <hostname/routes/markers>
content_lineage: PROVEN | PARTIAL | UNVERIFIABLE
effect_authority: <applied/withheld + owner boundary>
```

Never include credential values, raw environment contents, bearer tokens, signed URLs, or protected tenant payloads in the forensic packet.
