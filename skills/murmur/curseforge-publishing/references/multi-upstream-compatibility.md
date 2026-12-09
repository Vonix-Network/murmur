# Multi-upstream compatibility and provenance

Use this when a compatibility patch may support more than one port, fork, or repack of the same upstream mod.

## 1. Resolve identity before changing copy or licensing

For every claimed target, record:

- live CurseForge slug, project ID, display title, owner, game/version/loader, and exact file ID;
- the displayed licence and the linked source repository;
- the candidate build's actual dependency coordinate and the exact JAR it resolves;
- the target JAR's mod ID, version, licence metadata, relevant class/resource names, and SHA-256.

Do not treat a shared mod ID, version string, package name, or title as proof that two ports are the same project. A project page can describe a port while the source, licence, owner, and file lineage belong to a different project. If the repository compiles against one port but the description names another, stop and reconcile the candidate before publication.

A public project-page licence is platform evidence, not a complete rights determination. Preserve conflicting declarations instead of silently choosing the most permissive one; ask the platform or rights holder which upstream material controls the derivative decision.

## 2. Keep the patch licence separate from upstream licences

CurseForge's derivative-work gate asks whether the upstream is open-source and whether the page credits, links, and explains the differences. That gate does not by itself require the patch to adopt the same licence.

- If the patch contains no upstream code, art, textures, sounds, or bundled JAR, its own original code and resources can retain the project's selected open-source licence.
- State upstream licences and attribution separately; do not imply that the patch licence relicenses upstream material.
- If different supported ports publish different open-source licences, record each one and avoid a blanket statement that collapses them into one licence.
- Change the patch licence only after a rights review establishes that the candidate includes material whose licence requires that change; never switch to GPL merely to make a moderation form look aligned.

## 3. Parameterize the build target

Do not compile two same-mod-ID ports into one classpath. Select one exact target per build and make the selection visible in the build log.

A Gradle implementation should have the following shape:

```groovy
def target = providers.gradleProperty('upstream_target').orElse('port-a').get()
if (!['port-a', 'port-b'].contains(target)) {
    throw new GradleException("Unknown upstream_target '${target}'")
}

def upstreamDependency = target == 'port-b'
        ? "curse.maven:<slug>-<project-id>:<file-id>"
        : "<other-repository>:<artifact>:<version>"

dependencies {
    compileOnly upstreamDependency
}
```

For a CurseForge file, copy the exact Curse Maven coordinate shown on that file's page. Add the Curse Maven repository with a content filter for `curse.maven`; do not infer the artifact name from the downloaded JAR basename. Keep the project/file pin in properties or the lockfile, and make the verification task assert the selected group, module, and version/file ID.

Use one target property per build, for example:

```text
./gradlew clean build --no-daemon -Pupstream_target=port-a
./gradlew clean build --no-daemon -Pupstream_target=port-b
```

The built artifact may be byte-identical across targets, but each target still needs its own compile and runtime evidence because mixin signatures, metadata, resource precedence, and loader behaviour can diverge.

## 4. Run isolated packaged gates

Use a separate disposable game directory for every upstream target. Put the exact target JAR, its exact compatible dependencies, and the exact packaged patch JAR in that directory. Never swap target JARs inside one live test directory and then reuse its log.

Run the real packaged client path with the target property and a target-specific game directory, using the repository's headless display procedure when required:

```text
./gradlew runClient --no-daemon -Pupstream_target=port-a -Pgame_dir=<isolated-a> -Pselftest=true
./gradlew runClient --no-daemon -Pupstream_target=port-b -Pgame_dir=<isolated-b> -Pselftest=true
```

For each target, require all of the following before claiming support:

- the exact upstream JAR is present and its mod ID/version is read back;
- the exact patch JAR is the one built for the candidate;
- the client reaches a usable post-reload state;
- the target class or resource path is present;
- the fix-specific self-test passes;
- the negative control or documented absence path remains meaningful;
- the log identifies the target and contains no fatal loader, mixin, or linkage failure.

A compile against one port and a successful load against another is not a two-target gate. Keep per-target logs, artifact hashes, and target metadata together in the evidence packet.

## 5. Update public provenance copy from the matrix

Once every target has passed its gate, update the README and CurseForge description with:

- each target's exact project link and maintainer credit;
- a plain statement that the projects are separate ports when they are;
- the concrete change made by the patch and what it does not redistribute;
- each upstream licence as a separate attribution fact;
- the patch's own licence, explicitly limited to the patch's original contributions;
- an unofficial/not-affiliated statement for every named upstream.

Keep the CurseForge page concise. Put root-cause derivations, bytecode comparisons, and per-target logs in repository documentation, linked from the page if needed.

## 6. Short moderation reply pattern

When the owner needs a small ticket entry, use this order and stop:

```text
The project is a derivative compatibility patch for <upstream link>, whose live page lists <licence>. It credits and links the original project and explains that it adds <concrete difference> without redistributing the upstream JAR/code/assets. Please confirm whether this satisfies the open-source derivative requirement or identify the missing item.
```

Do not paste the full root-cause report into a short moderation field. If the platform identifies a different upstream or licence, freeze the current copy and re-run identity/provenance reconciliation before editing the candidate.
