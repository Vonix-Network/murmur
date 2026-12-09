# NeoForge range successor and GitHub read-back

Use this pattern for a small Minecraft compatibility release that widens a NeoForge support range.

## Exact compatibility change

1. Pin the target Minecraft/NeoForge cell and the existing helper/API bytecode contract.
2. Widen the embedded NeoForge dependency range only as intended, for example `[26.1.2.93,)` when later patch versions in that lane are the target.
3. If runtime activation also compares the loader version, update that guard from exact equality to a numeric lower-bound comparison.
4. Parse every version component as ASCII decimal digits before `Integer.parseInt`; reject null, blank, empty, signed, beta/qualified, and overflowed components. Add regression tests for `+26.1.2.93` and `26.1.2.+93`, not only `-beta`.
5. Keep unrelated guards fail-closed: exact Minecraft, exact companion API, helper-bytecode hash, dedicated-server side, and narrow Mixin target.
6. A material parser or metadata correction creates a successor pin; rebuild and review the successor instead of repairing a rejected candidate in place.

## Exact artifact and remote release closure

Record the final source commit/tree, artifact path, size, SHA-256, embedded metadata, build command/result, and verifier scope before publishing. Keep local dependency JARs and build/evidence directories out of the source commit.

After the owner-authorized GitHub effect:

- read back release state with `gh release view`;
- confirm tag and `main` point to the pinned commit with `git ls-remote`;
- download the published asset through `gh release download` into a separate read-back directory;
- compare local and downloaded size, SHA-256, and bytes;
- read back one source file from the GitHub API pinned to the exact commit and compare its bytes with the local file;
- record the release URL, asset URL, commit, digest, and any runtime limitation separately from acceptance.

A successful upload is not remote identity proof until the downloaded asset matches byte-for-byte.
