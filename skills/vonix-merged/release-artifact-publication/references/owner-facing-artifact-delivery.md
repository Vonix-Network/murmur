# Owner-facing Minecraft artifact delivery

When an owner requests a JAR for local testing or user-friendly usage, attach the exact verified local artifact directly using the platform's native file/media attachment mechanism rather than requiring SFTP retrieval. Before attaching, read back the exact path, verify ZIP integrity, record byte size and SHA-256, and ensure the filename/version/hash tuple matches the current candidate pin. A release-version correction creates a successor: update metadata, filename, documentation, and changelog, rebuild, and invalidate prior artifact hashes and verifier results until the successor is freshly verified. Direct attachment is delivery convenience only; it does not authorize deployment, publication, restart, or upgrade of a blocked runtime candidate.

## Deliver exactly one jar per cell

An owner retrying an install is usually installing the wrong file, not experiencing a new bug. Every superseded build left beside the current one is a trap, because the owner cannot tell them apart from a filename alone — `-test`, `-rc1`, and plain all look equally installable, and two of them may carry the SAME version string while differing in the fix that matters.

- **Delete superseded artifacts from the delivery directory** the moment a successor exists. Do not keep them "in case the owner wants the old one"; the old one is the defect.
- **Verify every jar in the directory, not just the one you intend to send**, and count how many carry the fix:

```bash
for J in *.jar; do
  printf '%-46s %s  marker=%s\n' "$J" "$(sha256sum "$J" | cut -c1-12)" \
    "$(unzip -p "$J" META-INF/mods.toml 2>/dev/null | grep -c 'IGNORE_ALL_VERSION')"
done
```

  A `marker=0` beside a `marker=1` is the whole diagnosis, and it takes one command.

- **When a fix is invisible in the mod list, give the owner a way to confirm which build they have.** The embedded version string is that way. State it explicitly: "your mods list should read X, not Y — if it says Y, it is still the old file." Without this the owner has no way to distinguish a stale install from a failed fix, and you will both spend another round guessing.
- **Rename for unmistakability when several builds have circled.** `Mohd-2.3.0-SERVERONLY-1.18.2.jar` beats `mod-1.18.2-2.3.0.jar` once the owner has already installed a wrong one once; the fix's identity belongs in the filename.
- **Both the source `build/libs` directory and the delivery directory accumulate.** `build/libs` retains prior versions, so a `*.jar` glob or `head -1` there will happily re-send a pre-fix jar. Pin the exact version in the selector AND delete stale copies from the handoff folder.

## Do not report a fix as delivered until you have re-run the failing path

A structural verification (manifest key present, bytecode level, class absence) proves the artifact was built correctly. It does not prove the owner's symptom is gone, and the two diverge exactly when the earlier verification was scoped to the wrong thing. After sending a fix:

1. Name every gate you checked, and name the one that reproduces the owner's symptom. If a gate for the symptom does not exist, say so plainly rather than presenting adjacent green checks as though they covered it.
2. Ask for the one observable that discriminates the builds (embedded version, a log line, an error string) so a repeat report is instantly diagnosable.
3. If the owner reports the symptom persists, suspect a stale artifact BEFORE suspecting the fix. Enumerate every jar on disk with the marker check above before writing any new code — in most repeat cases the answer is that the owner still has the previous file.
