# Rebuild, pin, successor Sol, then private unverified prerelease

Use when the owner asks to publish the next Minecraft JAR after a material source change, and asks whether another independent Sol is needed before a later test install.

This is not live-server install authority. Publication and install remain separate effects.

## Required order

```text
FRESH PARENT REBUILD → HASH THE NEW JAR → FREEZE SUCCESSOR PIN
→ INDEPENDENT SOL ON THAT EXACT PIN → PRIVATE UNVERIFIED PRERELEASE
→ SAME-PIN TEST INSTALL ONLY AFTER SEPARATE OWNER WORDS
```

## Rebuild invalidates historical JAR identity

IF a prior session recorded a same-filename JAR hash, THEN treat that hash as stale until a fresh parent rebuild is hashed.

1. Run the exact Java/toolchain parent gate from the candidate root.
2. Hash the rebuilt JAR after that gate.
3. Freeze the pin against the post-rebuild bytes, size, and SHA-256.
4. Do not reuse a historical hash, even when the filename and byte count match.

A matching size is not identity. A previous `alpha.N` filename is not the current artifact.

## Successor Sol is mandatory after material change

IF source, mixin set, config migration, packaged resources, or the JAR changed after the last complete Sol, THEN the prior Sol is historical only.

- Sol ACCEPT of pin N does not accept pin N+1.
- Advisory Sol on an unpatched predecessor (for example, “keep reduceLockRadius off”) does not bind a later patched successor.
- Launch Sol against the frozen successor pin before publication.
- Missing pack boot, `/tp`, live mixin apply, or worldgen timing is a residual operator gate, not automatic code REJECT, unless the source still contains the deadlock path or a concrete mixin/API defect.

## Another Sol before same-pin test install

IF the owner asks whether to run another Sol before deploying the just-accepted JAR, THEN answer from pin identity:

- Same pin, same SHA-256, no source/JAR change: no extra Sol. The remaining work is pack/runtime evidence.
- Any source, docs-that-rebuild, or JAR change: successor pin and fresh Sol first.

Do not invent a second Sol to stand in for a missing pack test.

## Private unverified successor on an existing repo

IF `gh repo view Vonix-Network/<slug>` already exists, THEN reuse it. Do not create a second repo.

1. Clone the existing private staging repo into a disposable directory. Do not publish from the dirty port/fork checkout.
2. Update only the allowlisted staging docs (`README.md`, `UNVERIFIED.md`) to the new pin, bytes, and SHA-256.
3. Keep the frozen JAR outside the git tree. Attach it only as a release asset.
4. Run `publish-private-repo-with-secret-audit` `scripts/pre-push-audit.sh` on the staging checkout. Filenames/counts only.
5. Commit with a local `git -c user.name=... -c user.email=...` identity. Do not set global git identity.
6. Create a distinct annotated tag `<embedded-version>-unverified`. Never overwrite an earlier tag.
7. `gh release create` with `--prerelease --verify-tag`. Keep `UNVERIFIED` in title, tag, and notes.
8. Download the remote asset independently and compare size, SHA-256, and bytes to the frozen local JAR.

Owner words such as `Publish Alpha N` authorize that one private unverified prerelease of the exact accepted pin. They do not authorize live install, world restore, public visibility, or a performance claim.

## Stop

- STOP if the pin still cites a pre-rebuild JAR hash.
- STOP if publication would use a predecessor Sol as acceptance of the successor.
- STOP if the owner asked only to publish and the next step would install to a live server.
- STOP if the remote download does not match the frozen local bytes.
