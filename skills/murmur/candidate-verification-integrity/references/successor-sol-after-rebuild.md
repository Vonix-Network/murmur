# Successor Sol after rebuild; same-pin install needs no extra Sol

Use when a Minecraft or other packaged candidate changed after a prior Sol, or when the owner asks whether another independent review is needed before a later test install.

This reference never authorizes publication or install.

## Rebuild first, then pin

IF a parent rebuild ran after the last recorded JAR hash, THEN that hash is stale.

1. Recompute size and SHA-256 from the post-rebuild artifact.
2. Freeze the successor pin against those bytes.
3. Do not copy a historical hash from an earlier session, even when the filename and byte count match.

A matching filename is not identity.

## Prior Sol is historical after material change

IF source, mixins, config migration, packaged resources, or the JAR changed after the last complete Sol, THEN that Sol cannot accept the current tree.

- Issue a successor pin.
- Dispatch a fresh independent Sol against that exact pin.
- An advisory on an unpatched predecessor does not bind a later patched successor.
- Missing pack boot, `/tp`, live mixin apply, or timing evidence belongs in residual operator gates unless the source still contains the deadlock path or a concrete mixin/API defect.

## Same-pin test install

IF the owner asks whether to run another Sol before installing the just-accepted JAR, THEN:

- Same pin and same SHA-256, no source/JAR change: no extra Sol. Remaining work is pack/runtime evidence under separate install authority.
- Any source or JAR change: successor pin and fresh Sol first.

Do not invent a second Sol to stand in for a missing pack test.
