# Variant Loader vs companion HEAD-cancel (IoB 1.18.2)

Live 2026-08-14: Isle of Berk 1.2.0 + Forge 40.3.12 + GeckoLib 3.0.57 + `iobvariantloader-2.7.0` + HybridsPlus / variant packs.

Companion `HEAD`-cancellable injects on stock `getModelLocation` / `getAnimationFileLocation` pinned the stock geo. VL remaps those same methods (`BaseDragonModelMixin` + `ModelRedirectUtil`). When the companion won, Stormcutter / Sourslurp / TimberJack exploded (detached cubes + magenta missing texture).

## Rules

- MUST NOT `HEAD`-cancel dragon geo / anim / texture lookups that VL remaps.
- Renderer `getRenderType` argument-reuse (`RenderType.entityCutoutNoCull(textureLocation)`) stays ALLOW if it uses the caller-supplied RL and does not pin a stock PNG.
- IF intern is wanted, inject at `RETURN` and replace only when `STOCK.equals(returned)` (null-safe). Do not concatenate namespace+path by hand.
- MUST NOT pin TerribleTerror `getModelLocation` (titan-wing branch) or dragon `getTextureLocation` (already a `getDragonVariant` tableswitch).
- Egg geo/texture: VL remaps those. Keep egg animation intern only if VL does not remap it.
- Delete-only of the colliding mixins is an acceptable visual fallback (Sol ACCEPT 2026-08-14). It is not a performance claim.

## Forge range vs compile pin

Compile pin `forgeVersion=40.3.0` is not the live reject. The reject was `mods.toml` `versionRange="[40.3.0,40.3.1)"` against live Forge `40.3.12`. Widen only the declared runtime range (`[40.3.0,40.4.0)`). Do not change the Gradle compile pin for that fix.

## Publication

A visual-compat prerelease is not a proven MSPT/FPS release. Keep GitHub Latest on the last accepted stable tag. Commit first, rebuild, then hash-check the remote asset. A dirty-tree jar hash is not the publication hash until rebuilt from that commit.
