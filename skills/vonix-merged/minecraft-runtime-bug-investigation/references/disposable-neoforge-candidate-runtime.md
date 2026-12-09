# Disposable NeoForge candidate runtime

Use this reference when repairing a rejected NeoForge mod stack locally.

## Candidate boundary

1. Preserve the pinned staging/source trees.
2. Copy each affected project to a disjoint bounded candidate root.
3. Make only candidate-local source, metadata, or config changes.
4. Record source/candidate identities and SHA-256 hashes before and after build.

## Packaging and discovery

- Inspect production JARs, not only build classes or source directories.
- Require `META-INF/neoforge.mods.toml` and expected implementation classes in each JAR.
- Inspect `META-INF/MANIFEST.MF`; an invalid or stale `FMLModType` such as `GAMEMOD` can make NeoForge skip the JAR before mod loading.
- Stage exact rebuilt JARs into a fresh server `mods/` directory and verify the runtime log contains the exact `jar(mods/<filename>)` entry and expected mod ID in the discovered mod list.
- A Gradle dev run showing `InDevFolderLocator` is useful for source boot, but is not packaged-JAR proof.

## Config and linkage gates

- For autosaved/generated config files, avoid an immediate filesystem existence assertion directly after creation. Use the loaded config object as the lifecycle success criterion, and separately record durable file creation after the runtime has settled.
- For linkage failures, verify both: (a) the class is present in the production JAR; and (b) the runtime classloader loads the packaged class in the combined stack. Source presence alone does not prove the classloader path.

## Runtime gates

Use a fresh world and bounded local port. Keep credentials absent unless separately authorized. Capture as independent evidence:

- boot readiness (`Done`/equivalent);
- exact mod discovery and initialization for every required mod;
- command registration;
- permission-provider integration and denied/default behavior where testable;
- available user-path probes (console commands or a local test player path);
- fatal, linkage, and configuration error scans;
- clean shutdown, including absence of shutdown-time exceptions and process exit.

Run the launcher using its documented default headless mode. Do not assume Gradle `--args='--nogui'` is valid for a ModDev run: if forwarded incorrectly, `--nogui` can be treated as a class name and fail before the server starts.

## Disposition

- `candidate_complete`: every required gate passed at the exact candidate hashes.
- `blocked`: candidate/build or partial runtime evidence exists, but one or more required probes (especially user-path or clean shutdown) were not exercised.
- `rejected`: a required gate failed with reproducible evidence at the exact candidate hashes.

Never infer completion from partial boot, copied-JAR presence, or source-set loading.