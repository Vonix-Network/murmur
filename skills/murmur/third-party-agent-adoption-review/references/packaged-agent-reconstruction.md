# Packaged and native-backed agent reconstruction

Use this reference when a third-party agent is distributed as a compiled executable, a bundled JavaScript application, a generated archive, or a host with native addons. The goal is provenance-backed behavior mapping, not decompilation theater and not installation.

## Evidence contract

Keep all extracted copies under a disposable review root. Never write back to the installed target. Maintain a small manifest containing:

- target path, file size, SHA-256, format, and filesystem identity;
- upstream repository URL plus exact tag/commit, or registry package/version and immutable download metadata;
- every extraction offset/length or container/frame identifier;
- extracted artifact hashes and validation commands;
- REA evidence identifiers and the exact queries that produced them;
- redaction status for environment/configuration values;
- commands, exit codes, limitations, and whether an effect was performed.

Treat `SOURCE_PRESENT`, `BINARY_IDENTIFIED`, `RUNTIME_OBSERVED`, `CANDIDATE_COMPLETE`, and `ACCEPTED` as different states. Do not promote one into another.

## Ordered procedure

### 1. Pin the installed target and source candidate

1. Compute identity without mutating the target:

```text
terminal(command="stat --printf='%n\\n%s\\n%F\\n' <target> && sha256sum <target>", workdir="<review-root>", timeout=60)
terminal(command="file <target> && readelf -h -S -n <target>", workdir="<review-root>", timeout=60)
```

   Done when: path, size, format, SHA-256, architecture, and relevant sections/notes are recorded.
2. Resolve the upstream ref or registry version with a read-only lookup. Record the exact commit/tag or package metadata, including `dist.shasum` and `dist.integrity` where the registry provides them. Do not infer the installed version from a filename or `--version` output alone.
3. If the target, source/ref, or package identity is ambiguous, STOP and report the identity blocker. Do not continue with a guessed candidate.

### 2. Use REA for bounded binary evidence

Open the exact target with REA, then request only the read-only views needed for the current question. A normal first pass is:

```text
mcp__rea__open_binary
mcp__rea__binary_overview
mcp__rea__inspect_binary_layout
mcp__rea__search_strings
mcp__rea__inspect_native_exports
```

Use retained evidence IDs in the report. If a result is truncated, preserve the evidence ID but do not treat the omitted tail as absent; narrow the query to a procedure, string family, export set, or address range and record the limitation. Prefer REA's retained evidence over retyping a large terminal dump.

Done when: the target's packaging boundary, architecture, likely entry points, and evidence limitations are explicit.

### 3. Extract embedded payloads into scratch

First obtain section offset and size from the binary layout or a verified ELF/packager inspection. Then use a seek/read extraction into the review root when a section dumper cannot safely read the open executable:

```python
from pathlib import Path

src = Path("<target>")
out = Path("<review-root>/<section-name>.bin")
offset = int("<offset-from-layout>", 0)
size = int("<size-from-layout>", 0)
with src.open("rb") as fh:
    fh.seek(offset)
    data = fh.read(size)
if len(data) != size:
    raise SystemExit(f"short read: {len(data)} != {size}")
out.write_bytes(data)
```

Record the offset, requested length, actual length, and SHA-256. Do not use an extraction method that overwrites or rewrites the installed executable.

For Bun-like bundles, scan the extracted bytes for module markers such as `// packages/`, `// crates/`, and `// @bun @bytecode`. Sort marker offsets, slice each interval into a named scratch artifact, and compare the recovered module with the exact upstream file. A marker or string is only a navigation aid; confirm the implementation and control flow.

For other packagers, replace the markers with the container's documented module/resource table and record the equivalent boundaries. If no reliable boundary can be established, report the payload as opaque rather than inventing module contents.

### 4. Recover and validate native artifacts

When the payload may contain compressed native artifacts:

1. Search the extracted container for the format magic (for zstandard, `28 b5 2f fd`) and record every candidate offset.
2. Decode candidates independently into scratch. Prefer an exact frame boundary or a streaming decoder that stops at the frame end; do not feed the entire remainder of the bundle to a decoder and call a partial output valid.
3. Keep only outputs that decode successfully and validate as the expected artifact (`file`, ELF header/sections/notes, or the relevant platform equivalent).
4. Hash each output and record variant names. For CPU-dispatched addons, inspect the loader's selection logic, host feature flags, and explicit override variables before claiming which artifact the host runs.

Example validation gate:

```text
terminal(command="file <artifact> && readelf -h -S -n <artifact> && sha256sum <artifact>", workdir="<review-root>", timeout=120)
```

Done when: every retained native artifact has a valid container/frame explanation, successful decode evidence, expected format, and digest. A candidate frame that only produces bytes is not accepted.

### 5. Triangulate provenance and classify differences

Compare, at minimum, the installed artifact, the embedded extracted artifact, and the canonical release/registry artifact. Use the package registry's published integrity values when available:

```text
terminal(command="cmp -s <a> <b>; printf 'cmp_exit=%s\\n' $?; sha256sum <a> <b>", workdir="<review-root>", timeout=120)
terminal(command="cmp -l <a> <b> | python3 <bounded-diff-probe>", workdir="<review-root>", timeout=120)
```

For each mismatch, record the first differing offset, differing byte runs, equal/different size, and whether the difference is in metadata, a version sentinel, or executable code. If the offset is in code, inspect a bounded disassembly window around it and compare the actual instructions. Do not label a real code-byte mismatch as harmless stamping merely because the files have the same size or release version.

Use `dist.shasum` and `dist.integrity` for the algorithms they declare; never compare an SRI value directly with a SHA-256 string. If no canonical artifact is available, mark provenance unresolved rather than treating the embedded copy as canonical by assertion.

### 6. Cross-check behavior against source

Map recovered modules to upstream source at the pinned ref and trace the paths that matter to the adoption question:

- configuration-directory and environment resolution;
- settings merge order and project/global overlays;
- provider/API registry and model-role/model-resolution fallbacks;
- native loader and CPU-variant selection;
- subprocess, network, credential, filesystem, and external-effect boundaries.

Use source control flow, tests, release scripts, and loader code together. A README, string match, source file, or successful build cannot prove deployed or user-path behavior. If the bundle and source disagree, report both identities and isolate the disagreement instead of silently choosing the more convenient one.

### 7. Produce and self-check the report

Write an evidence-backed report with the adoption contract plus the reconstruction fields:

```text
STATUS=ADOPT|ADOPT_WITH_GATES|REJECT_FOR_NOW
SOURCE=<exact repository/ref or package/version>
TARGET=<path, format, size, SHA-256>
BUNDLE=<section/container and extraction evidence>
NATIVE=<artifact names, frame/offset evidence, hashes, variant selection>
BEHAVIOR=<source/bundle/module paths and confirmed boundaries>
GATES=<commands, exit codes, retained evidence IDs>
LIMITATIONS=<truncation, unavailable runtime paths, unresolved provenance>
BLOCKERS=<none or exact blocker>
OWNER_ACTIONS=<none or separate effect authority>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
```

Before claiming completion, run a small file-backed assertion probe that checks the required status, target/canonical digests, evidence identifiers, redaction, and effect status. Also assert that superseded or contradictory wording is absent. Exit nonzero on any failed assertion; do not report the prose as complete merely because the file was written.

## Reusable pitfalls

- **Do not equate source presence with deployed behavior.** The shipped executable may contain a different bundle, generated code, or native addon.
- **Do not use strings as semantic evidence.** Strings locate code; control flow, source comparison, and runtime evidence establish behavior.
- **Do not treat a truncated REA view as a negative finding.** Narrow the query or retain the limitation; absence from the returned window is not absence from the binary.
- **Do not trust a failed broad regex/search as proof of no matches.** Search important tokens separately and write counts or matched offsets to an evidence file when terminal output may collapse.
- **Do not decode a whole trailing payload as one compressed frame.** Bound each frame and validate the complete decoded artifact, because a partial or concatenated decode can look plausible.
- **Do not call equal size or a release filename proof of equality.** Hashes, byte comparison, and bounded disassembly distinguish metadata changes from executable changes.
- **Do not preserve credentials while collecting environment or config evidence.** Record variable names, paths, and redacted presence only.
- **Do not execute the reviewed package to fill a missing read-only fact.** A runtime observation is a separate, authorized lane with its own data and effect gates.
