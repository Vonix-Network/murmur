---
name: minecraft-render-attribution
description: Use when visual cause is disputed. Prove render ownership.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-render-attribution sha256:82a1982b9da49796; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft render attribution

## When to Use

A screenshot, report, or visual regression may have multiple client-side render owners, or a bytecode fix has not produced confirmed visual closure.

## Do not use it when

The exact client path, renderer, and controlled visual regression are already independently established; use the owning implementation/release skill instead.

## Core distinction

Separate these claims:

- **Defect proven:** a mod contains a bad render state or transformation.
- **Path proven:** that renderer drew the reported object in the affected client.
- **Symptom closed:** the exact client/world A/B shows the reported artifact gone.

Never promote the first claim into the second or third.

## Workflow

1. Pin the exact client context: Minecraft/loader versions, complete client mod list and hashes, shader-pack state, world/dimension, camera position, and the client log. A server mod list or server log is not a visual-client identity.
2. Treat screenshots and vision descriptions as hypotheses. Classify the object as sky/celestial, world block/block entity, entity, particle, shader, or post-process only after checking crosshair/F3 state and the matching runtime.
3. Inventory competing render owners from the exact installed JARs. Search archive entries for `sun`, `sky`, `celestial`, `glow`, `light`, `shader`, and `render`; inspect relevant classes, resources, mixin configs, and call sites.
4. Inspect the selected render path with bytecode tools such as `javap -p -c -v`. A `GL_ALWAYS`, `NO_DEPTH_TEST`, or similar symbol merely present in an archive is not active-path evidence; prove that the reported object selects that state.
5. Run an exact-client controlled A/B: same world, camera, settings, and scene with the candidate disabled/enabled or the suspected owner isolated. Require a fresh capture and runtime log for both sides. If the exact world/client is unavailable, mark visual attribution and closure unavailable rather than guessing.
6. Keep artifact verification separate from visual verification. Build/hash/bytecode gates can accept a candidate artifact, but they do not authorize pack shipping or prove the screenshot-specific symptom is fixed.

## Stop conditions

- STOP on a missing exact client context, mismatched JAR hash, or uncontrolled scene when reporting visual attribution.
- STOP if a screenshot interpretation conflicts with block/entity/runtime evidence; report the conflict instead of averaging the claims.
- STOP if a competing renderer is found but its active call path is not established; label it a candidate, not the cause.

## Verification checklist

- [ ] exact client identity is pinned;
- [ ] screenshot interpretation is corroborated by runtime evidence;
- [ ] all plausible client render owners were inventoried;
- [ ] the active render type/depth state was traced to the reported object;
- [ ] controlled A/B captures exist for the exact world/client, or the visual gate is explicitly unavailable;
- [ ] artifact, visual attribution, symptom closure, and pack/deployment authority are reported separately.

## Report format

```text
DEFECT=<proven|unproven>
PATH=<proven|unproven>
SYMPTOM=<closed|open|unavailable>
CANDIDATES=<exact owners and evidence>
CLIENT=<pinned identity or missing inputs>
ARTIFACT=<path/hash or none>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
OWNER_ACTIONS=<none or exact next evidence/effect>
```
