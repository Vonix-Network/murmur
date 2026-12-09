# Mod/JAR deployment

Before upload, pin exact artifact provenance, MC/loader/Java target, version, dependency metadata, license where relevant, and hash/fingerprint when available. Reject `latest`, unknown JARs, stale release snapshots, unreviewed substitutions, and mismatched `mods.toml`/`neoforge.mods.toml` ranges.

Create a real backup/read-back of affected files, stage a reversible candidate, verify old/new inventory, and keep signed URLs inside bounded scripts only. For client-API cross-directory swaps, keep the rename `root` at `/` and use relative `staging/...` → `mods/...` paths; a source-subdirectory root can create a nested destination while returning a misleading `204`. Hash/read back the final `/mods` binaries before start. After start, require intended mod init, fresh latest.log readiness (`Done (` where applicable), a Minecraft status handshake when an allocation is available, stable state, and feature-specific smoke evidence. Roll back on failed gates rather than removing a dependency blindly.

When one sibling live server already carries a newer first-party JAR, treat it as a candidate source—not automatic approval. Download the exact live artifact, record its filename, byte size, loader metadata, and SHA-256, compare per-server versions, preserve server-specific configs/tokens, and apply it to the older server only under separate owner effect authority. A later current JAR does not erase a crash that occurred under the older JAR; correlate the crash timestamp with the artifact version actually loaded.

Detailed branches: `references/vonix-mod-fleet-version-audit.md`, `references/vonix-related-mod-fleet-update-wave.md`, `references/signed-url-upload-pattern.md`, `references/vsu-sqlite-jpms-collision.md`, and `references/luckperms-java-compat.md`.
