# Forge userdev namespace closure

Use this reference when a ForgeGradle userdev task must exercise an exact packaged companion JAR alongside Minecraft and other mods.

## Pin the two namespaces

ForgeGradle commonly compiles against official-mapped development classes and reobfuscates the distributable companion JAR to the loader's production/SRG namespace. A runtime gate must therefore pin both sides:

- development cell: Minecraft, Forge userdev, mappings, Java, and dependency artifacts used by `compileOnly`/`runtimeOnly`;
- packaged cell: exact candidate JAR path, byte count, SHA-256, loader metadata, and the disposable runtime root.

Do not treat a raw production dependency copied from a server pack as interchangeable with the mapped dependency used by official-mapped userdev.

## Correct staging procedure

1. Build the candidate from the pinned source tree and record its final JAR hash.
2. Resolve the exact ForgeGradle-mapped dependency artifacts for the target IoB/GeckoLib versions. Prefer the project's deobfuscated dependency cache or the same mapping task that supplies `runtimeOnly`; do not copy raw SRG/production JARs into an official-mapped userdev runtime.
3. Stage one copy of the candidate and one mapped copy of each required dependency in a fresh runtime `mods/` directory. Hash every staged input before launch.
4. If the build's `runServer` task still supplies source-set coordinates, pass an explicit runtime-artifact mode or equivalent and inspect the log for duplicate discovery. Require the loader to select the exact candidate JAR, not merely `build/classes` or `build/resources`.
5. Capture the candidate load marker, Mixin application marker, readiness marker (`Done (`), shutdown result, and complete fatal/linkage scan.

## Classification rules

- `PASS` requires the exact candidate to be discovered, the expected Mixin or feature marker to appear, readiness to reach `Done (`, no candidate-specific fatal/linkage error, and bounded shutdown.
- If the candidate load marker and its Mixin application marker appear, but an IoB/GeckoLib dependency throws `NoSuchFieldError`, `NoSuchMethodError`, or registry fallout caused by namespace mismatch, classify the attempt as `EXTERNAL_PACK_BLOCKED` or `HARNESS_FAIL` and rerun with mapped dependencies. Do not blame or accept the candidate from that attempt.
- A generic `ClassNotFoundException` or dependency warning is not enough to classify the candidate; identify the exact missing or mismatched class and whether it was intentionally optional.
- A clean source-set userdev boot is not packaged-JAR proof. Keep source coordinates and exact-artifact boot evidence separate.

## Evidence closure

Record, together:

- candidate path, bytes, SHA-256, and source commit/tree;
- each mapped dependency path and hash;
- Forge/Minecraft/Java/mappings identity;
- fresh runtime root, port, and log path/hash;
- selected mod files from the loader log;
- candidate feature/Mixin markers;
- readiness and shutdown result;
- exact classification and any remaining client or matched-workload gates.

Never carry a predecessor runtime result across a candidate rebuild or a dependency-staging correction. A dependency-closure correction changes the runtime evidence tuple and requires a fresh gate, while the source candidate remains unchanged if no source or artifact bytes changed.
