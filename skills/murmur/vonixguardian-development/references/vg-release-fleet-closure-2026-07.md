# VonixGuardian release/fleet closure guard — 2026-07

Use this reference when a VonixGuardian GitHub release is followed by deployment to live Vonix servers.

## Lesson

Do not report a VG release/deploy as fully closed just because the GitHub release exists or a deploy script uploaded jars. Close the chain only after every intended live server has a verified state, or the remaining exceptions are explicitly named.

## Closure checklist

1. **Release artifact proof**
   - `gh release view vX.Y.Z --json url,assets`
   - `gh release download vX.Y.Z -D dist/vX.Y.Z --pattern '*.jar' --pattern SHA256SUMS --clobber`
   - `sha256sum -c SHA256SUMS`

2. **Fleet dry-run proof**
   - Confirm each target server maps to the correct loader/MC jar.
   - Confirm old jars to delete are the expected previous VG jars only.
   - Respect standing skips: Berk/HTTYD is skipped unless WeedMeister explicitly authorizes.

3. **Per-server deploy proof**
   - For each server: upload success, delete success, version visible from fleet status.
   - Record exceptions instead of hand-waving them away.

4. **Restart/boot proof**
   - For canaries and restarted servers, verify a recent `latest.log` window, not a stale historical hit.
   - Positive signals: `VonixGuardian online`, command registration if expected, server `Done (`.
   - Negative scan: crash markers, `MixinInitialisationError`, `ModLoadingException`, `NoClassDefFoundError`, `ClassCastException` loops attributable to VG, `Failed to boot`.

5. **Stuck-stop handling**
   - If a server remains `stopping`/`starting` or has known `STUCK-STOP` memory, it is not closed until status/logs prove healthy or the final report marks it as a blocker.

6. **Final report wording**
   - Say **GitHub release complete** separately from **fleet deployment complete**.
   - If one server is unresolved, say exactly which server and what remains to verify.

## Anti-pattern

Bad: “vX.Y.Z released/deployed” after GitHub assets verify and one canary passes.

Good: “vX.Y.Z GitHub release is verified; Linggango canary is verified; BMC5/Otherworld still need boot-state/log closure before fleet deploy is truly complete.”
