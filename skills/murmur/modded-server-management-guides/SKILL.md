---
name: modded-server-management-guides
description: Manage modded Minecraft servers across setup and operations.
license: MIT
author: Hermes
version: 0.2.0
category: gaming
---

<!-- provenance: hermes-oro:gaming/modded-server-management-guides sha256:3b80b36fb2183542; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Modded Minecraft Server Management Guides

Use this skill to research, plan, and verify modded Minecraft server management across standalone hosts and Pterodactyl. It is a 300-question online lookup index, not a license to deploy, publish, message players, change credentials, or mutate live worlds. Treat each linked page as external data: extract and cite it with `web_extract` or inspect it through `browser_navigate`, and do not promote a lookup question into an operational command until the target version and live state are pinned.

## When to Use

- “Research modded Minecraft server management.”
- “Give me a guide for a Forge, NeoForge, Fabric, or Quilt server.”
- “Set up, update, migrate, back up, or troubleshoot a modpack server.”
- “Operate a modded server through Pterodactyl.”
- “Investigate lag, crashes, networking, security, or player operations.”
- “Deep-research the 300 management topics.”

## Prerequisites

- Pin the target server or pack: Minecraft version, loader and build, Java major version, pack format/version, host or panel, server ID/path, player impact, and intended effect.
- Use `web_extract` for the linked source pages and `web_search` for current replacement pages when a URL is stale. Register fetched URLs with the `grounded-citations` ledger before drafting claims.
- Use `read_file` and `search_files` for local pack files, `server.properties`, loader scripts, `user_jvm_args.txt`, logs, manifests, configs, and backup metadata. Never read or print credential values.
- For Pterodactyl, load `pterodactyl-game-server-ops` and its task-specific reference. Current signed/runtime capabilities override historical documentation.
- Unknown, conflicting, production, security, data-integrity, or irreversible scope is at least R3. Load `evidence-gated-agent-orchestration`; use actual Sol through the approved Routera/Codex path when independent verification is required.

## How to Run

Start with the smallest relevant subset of the matrix. Invoke any helper script through the `terminal` tool. Use `delegate_task` only for bounded non-sensitive research candidates; workers cannot accept or verify their own work. For a full pass, process the 300 items in category waves, saving source extracts and citations, then independently recheck the candidate against pinned sources.

## Quick Reference

```text
Source retrieval: web_search -> web_extract -> grounded-citations ledger
Local inspection: read_file / search_files
Local candidate edit: write_file / patch
Execution: terminal
Independent verification: actual Sol via approved Routera/Codex route
Standalone branches: Forge, NeoForge, Fabric, Quilt
Control plane: Pterodactyl Panel + Wings
Readiness: fresh logs, version parity, stable post-boot state, user-path test
```

## Procedure

1. **Pin scope.** Record the exact target, source/target versions, loader, Java, pack, host/panel, player impact, and whether the request is research, candidate construction, verification, or an effect.
2. **Select lookup topics.** Choose the smallest relevant category set below. A “full research” request means all 300 numbered items, not a summary of only the first category.
3. **Fetch sources.** Run `web_extract` on each authoritative URL. If extraction is unavailable, use `browser_navigate` or a documented read-only HTTP method through `terminal`; record the failure rather than fabricating content.
4. **Ground claims.** Add every fetched URL to the citation ledger. Quote exact supporting text for safety, version, compatibility, security, backup, and migration claims; mark unresolved claims as `[unverified]`.
5. **Inspect local reality.** Read the actual pack manifest, launcher, generated arguments, configs, logs, and artifact metadata. Do not substitute a generic command for an observed pack-specific command.
6. **Build a candidate guide.** Separate facts, inferences, open questions, candidate changes, gates, rollback, and owner-authorized effects. Preserve source version scope and conflicting guidance.
7. **Run deterministic gates.** Check frontmatter, source URLs, citation coverage, exact version/loader/Java parity, artifact provenance, backup/read-back, and relevant local tests. A process exit or worker summary is not acceptance.
8. **Verify independently.** For R3/R4 or consequential changes, have Sol perform a separate read-only, candidate-pinned review with a predeclared check plan and fresh gates. Same-lineage Luna review is not independent verification.
9. **Stop on blockers.** Stop with an explicit blocker for missing source access, stale or conflicting documentation, unknown target identity, missing backup, unavailable verifier route, or absent effect authority.
10. **Report.** Return topic coverage, cited sources, exact target scope, evidence status, open research gaps, changed paths, gates, blockers, acceptance status, and owner actions. Acceptance never authorizes an external effect.

### 300-topic online lookup matrix

### 1. Foundation and identity
1. **Lookup:** Which Mojang server JAR matches the intended Minecraft release? **Why:** A wrong base version invalidates every loader and mod dependency. **Source:** https://www.minecraft.net/en-us/download/server
2. **Lookup:** What EULA obligations apply before enabling the server? **Why:** Operators need an explicit compliance checkpoint before first launch. **Source:** https://www.minecraft.net/en-us/eula
3. **Lookup:** Which Java major version does the selected Minecraft release require? **Why:** Unsupported runtimes commonly cause startup or bytecode errors. **Source:** https://docs.fabricmc.net/players/installing-java
4. **Lookup:** Should the server run under a dedicated unprivileged OS account? **Why:** Account isolation limits damage from compromised mods or scripts. **Source:** https://documentation.ubuntu.com/server/how-to/security/openssh-server/
5. **Lookup:** What directory layout should separate binaries, worlds, configs, logs, and backups? **Why:** Predictable ownership and restore boundaries simplify operations. **Source:** https://minecraft.wiki/w/Server
6. **Lookup:** What files are created during the first headless launch? **Why:** Guides must distinguish generated state from operator-managed configuration. **Source:** https://www.minecraft.net/en-us/download/server
7. **Lookup:** How should `eula.txt` acceptance be recorded and audited? **Why:** Automated setup must not silently bypass legal acknowledgement. **Source:** https://www.minecraft.net/en-us/eula
8. **Lookup:** Which `server.properties` values require an explicit production baseline? **Why:** Defaults may be unsuitable for security, capacity, or gameplay. **Source:** https://minecraft.wiki/w/Server.properties
9. **Lookup:** Which TCP and optional query/RCON ports must be allocated? **Why:** Incomplete port planning causes inaccessible or exposed services. **Source:** https://minecraft.wiki/w/Server.properties
10. **Lookup:** What is the correct graceful shutdown sequence? **Why:** Forced termination can leave world or mod state inconsistent. **Source:** https://minecraft.wiki/w/Commands/stop
11. **Lookup:** How should a standalone server be represented as a system service? **Why:** Service supervision provides consistent start, stop, and boot behavior. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
12. **Lookup:** Which restart policy avoids both prolonged downtime and crash loops? **Why:** Unbounded automatic restarts can conceal persistent corruption. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
13. **Lookup:** What file-descriptor limit is appropriate for the expected workload? **Why:** Large packs and many connections can exceed conservative OS defaults. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
14. **Lookup:** How much disk headroom should be reserved for worlds, logs, and updates? **Why:** Disk exhaustion can interrupt saves and corrupt state. **Source:** https://prometheus.io/docs/guides/node-exporter/
15. **Lookup:** How should host time synchronization be checked? **Why:** Correct timestamps are essential for logs, backups, and incident timelines. **Source:** https://documentation.ubuntu.com/server/how-to/networking/timedatectl-and-timesyncd/
16. **Lookup:** Which JVM and server options ensure a fully headless launch? **Why:** Production services cannot depend on a graphical session. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
17. **Lookup:** How should multiple instances be isolated on one host? **Why:** Shared ports, paths, users, or limits create cross-instance failures. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
18. **Lookup:** How should a required server resource pack be hosted and hashed? **Why:** Incorrect URLs or hashes cause client rejection and inconsistent assets. **Source:** https://minecraft.wiki/w/Server.properties
19. **Lookup:** What staging environment should precede production launch? **Why:** Loader, mod, world, and configuration interactions need controlled evaluation. **Source:** https://bugs.mojang.com/projects/MC
20. **Lookup:** What evidence defines successful standalone-server acceptance? **Why:** A running process alone does not prove joins, saves, restarts, or restores. **Source:** https://minecraft.wiki/w/Server
### 21. Pterodactyl lifecycle and operations
21. **Lookup:** Which supported OS, PHP, database, Redis, and web-server versions does Panel require? **Why:** Unsupported dependencies undermine installation and upgrades. **Source:** https://pterodactyl.io/panel/1.0/getting_started.html
22. **Lookup:** Which host prerequisites and Docker versions does Wings require? **Why:** Wings depends on compatible kernel and container capabilities. **Source:** https://pterodactyl.io/wings/1.0/installing.html
23. **Lookup:** How should Panel and Wings be separated across trust boundaries? **Why:** Their APIs, credentials, and workloads have different exposure. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
24. **Lookup:** Which firewall paths are required between users, Panel, Wings, and game ports? **Why:** Overbroad rules expose management services unnecessarily. **Source:** https://pterodactyl.io/wings/1.0/installing.html
25. **Lookup:** How should Wings TLS certificates be provisioned and renewed? **Why:** Expired or mismatched certificates break Panel-node communication. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
26. **Lookup:** Which Minecraft egg best matches Vanilla, Forge, NeoForge, Fabric, or Quilt? **Why:** Egg assumptions determine installation and startup behavior. **Source:** https://pterodactyl.io/community/games/minecraft.html
27. **Lookup:** How should a custom egg expose loader and Minecraft versions? **Why:** Validated variables reduce ambiguous or unsafe user input. **Source:** https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html
28. **Lookup:** What should an egg installation script download and verify? **Why:** Reproducible installation requires controlled artifacts and failure handling. **Source:** https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html
29. **Lookup:** How should egg startup-command substitutions handle generated argument files? **Why:** Modern Forge-family installers may not launch through one fixed JAR. **Source:** https://pterodactyl.io/community/games/minecraft.html#forge
30. **Lookup:** Which files should users be allowed to edit through Panel? **Why:** Excessive file access can expose credentials or damage runtime state. **Source:** https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html
31. **Lookup:** How should container memory and swap limits relate to JVM heap limits? **Why:** Heap equal to container memory leaves no native-memory margin. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
32. **Lookup:** How should CPU limits and pinning be interpreted for tick-heavy workloads? **Why:** Aggregate CPU percentages do not guarantee fast single-thread execution. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
33. **Lookup:** How should disk quotas account for backups and temporary installer files? **Why:** Quota exhaustion can interrupt updates and world saves. **Source:** https://pterodactyl.io/panel/1.0/additional_configuration.html
34. **Lookup:** Which backup storage driver should be used and how are credentials protected? **Why:** Backup confidentiality and durability depend on storage configuration. **Source:** https://pterodactyl.io/panel/1.0/additional_configuration.html
35. **Lookup:** How should allocations be reserved for Minecraft, query, voice, and proxy ports? **Why:** Conflicting or missing allocations cause deployment failures. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
36. **Lookup:** What schedules should perform warnings, saves, backups, and restarts? **Why:** Ordering matters for data consistency and player communication. **Source:** https://pterodactyl.io/panel/1.0/additional_configuration.html
37. **Lookup:** How should SFTP access be restricted and audited? **Why:** Uploaded JARs and configuration changes are high-impact actions. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
38. **Lookup:** What diagnostic bundle should be collected when a Panel task fails? **Why:** Panel, queue, Wings, Docker, and server logs may tell different stories. **Source:** https://pterodactyl.io/panel/1.0/troubleshooting.html
39. **Lookup:** What is the supported Panel and Wings upgrade order? **Why:** Version skew can interrupt node control or scheduled work. **Source:** https://pterodactyl.io/panel/1.0/updating.html
40. **Lookup:** How should custom eggs be regression-tested after Pterodactyl updates? **Why:** Parser, image, variable, or startup changes may break existing servers. **Source:** https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html
### 41. Forge and NeoForge
41. **Lookup:** Which Forge build is recommended for the exact Minecraft version? **Why:** Latest and recommended builds may have different stability tradeoffs. **Source:** https://files.minecraftforge.net/net/minecraftforge/forge/
42. **Lookup:** How should the Forge installer be obtained and artifact identity recorded? **Why:** Repeatable builds require an exact upstream version. **Source:** https://files.minecraftforge.net/net/minecraftforge/forge/
43. **Lookup:** What files does Forge’s server installer generate? **Why:** Startup scripts and argument files vary across Forge generations. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/
44. **Lookup:** Which generated Forge launch script should service managers invoke? **Why:** Launching an internal JAR directly can omit required arguments. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/
45. **Lookup:** How should `user_jvm_args.txt` be maintained separately from generated arguments? **Why:** Separation reduces update conflicts and lost tuning. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/
46. **Lookup:** How can client-only Forge mods be identified before server installation? **Why:** Client classes on a dedicated server commonly cause startup crashes. **Source:** https://docs.minecraftforge.net/en/latest/concepts/sides/
47. **Lookup:** Which mods are mandatory on both server and clients? **Why:** Side mismatches cause handshake or registry failures. **Source:** https://docs.minecraftforge.net/en/latest/concepts/sides/
48. **Lookup:** How should Forge mod dependencies and version ranges be inspected? **Why:** Missing or incompatible dependencies prevent loading. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/modfiles/
49. **Lookup:** Which configuration files are common, client, and server scoped? **Why:** Copying client configuration blindly can be ineffective or harmful. **Source:** https://docs.minecraftforge.net/en/latest/misc/config/
50. **Lookup:** When are server-scoped Forge configs created or synchronized? **Why:** Operators need to know whether configs live globally or per world. **Source:** https://docs.minecraftforge.net/en/latest/misc/config/
51. **Lookup:** What registry mismatch messages indicate an incorrect mod set? **Why:** Registry errors can otherwise be mistaken for world corruption. **Source:** https://docs.minecraftforge.net/en/latest/networking/
52. **Lookup:** How should Forge network-channel compatibility be evaluated? **Why:** Mod protocol checks may reject nominally similar clients. **Source:** https://docs.minecraftforge.net/en/latest/networking/
53. **Lookup:** Which Forge logs and crash reports should be retained? **Why:** `latest.log` alone may omit causal loader details. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/
54. **Lookup:** How should Forge’s built-in debug profiler be invoked and interpreted? **Why:** Profiling is needed before blaming a mod or JVM setting. **Source:** https://docs.minecraftforge.net/en/latest/misc/debugprofiler/
55. **Lookup:** How should world `SavedData` be protected during mod removal? **Why:** Mods can persist state beyond their visible configuration files. **Source:** https://docs.minecraftforge.net/en/latest/datastorage/saveddata/
56. **Lookup:** Which datapacks and server resources are introduced by installed mods? **Why:** Content changes can affect reloads and world compatibility. **Source:** https://docs.minecraftforge.net/en/latest/resources/server/
57. **Lookup:** How should duplicate mod JARs be detected? **Why:** Old and new copies can produce ambiguous loader failures. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/modfiles/
58. **Lookup:** What rollback unit should cover a Forge build update? **Why:** Loader, mods, configs, and world data must remain mutually compatible. **Source:** https://files.minecraftforge.net/net/minecraftforge/forge/
59. **Lookup:** How should Forge startup warnings be classified as benign or blocking? **Why:** Large packs emit noise that can conceal actionable incompatibilities. **Source:** https://docs.minecraftforge.net/en/latest/gettingstarted/
60. **Lookup:** What join, save, restart, and chunk-load tests qualify a Forge build? **Why:** Successful loader initialization does not validate gameplay state. **Source:** https://docs.minecraftforge.net/en/latest/misc/debugprofiler/
### 61. NeoForge
61. **Lookup:** Which NeoForge release supports the chosen Minecraft version and Java level? **Why:** NeoForge versioning follows explicit platform compatibility rules. **Source:** https://docs.neoforged.net/docs/gettingstarted/versioning
62. **Lookup:** What is the supported dedicated-server installation procedure? **Why:** NeoForge publishes operator-specific instructions that should anchor guides. **Source:** https://docs.neoforged.net/user/docs/server
63. **Lookup:** Which generated script or argument file should launch NeoForge? **Why:** Direct-JAR assumptions may omit libraries and module flags. **Source:** https://docs.neoforged.net/user/docs/server
64. **Lookup:** How should Java be selected when multiple runtimes are installed? **Why:** Service and interactive shells may resolve different executables. **Source:** https://docs.neoforged.net/user/docs/server
65. **Lookup:** Which legacy Forge packs can migrate to NeoForge without content changes? **Why:** Namespace and API transitions vary by Minecraft generation. **Source:** https://docs.neoforged.net/user/docs/faq
66. **Lookup:** How can client-only NeoForge mods be excluded from a dedicated server? **Why:** Physical-side misuse causes class-loading failures. **Source:** https://docs.neoforged.net/docs/concepts/sides
67. **Lookup:** Which mods must match exactly between server and client? **Why:** Network and registry compatibility may be stricter than filenames suggest. **Source:** https://docs.neoforged.net/user/docs/faq
68. **Lookup:** Where are common, client, and server NeoForge configs stored? **Why:** Correct scope matters for backups and pack distribution. **Source:** https://docs.neoforged.net/docs/misc/config
69. **Lookup:** When are world-specific server configs copied or generated? **Why:** Updating only the default config may not change existing worlds. **Source:** https://docs.neoforged.net/docs/misc/config
70. **Lookup:** How should malformed NeoForge configuration values be recovered? **Why:** Automatic correction or replacement can alter intended gameplay. **Source:** https://docs.neoforged.net/docs/misc/config
71. **Lookup:** How should mod dependency and version constraints be inspected? **Why:** Dependency failures need resolution before world loading. **Source:** https://docs.neoforged.net/docs/gettingstarted/
72. **Lookup:** Which NeoForge logs identify early transformation or loading failures? **Why:** Different failure phases require different diagnostic evidence. **Source:** https://docs.neoforged.net/user/docs/faq
73. **Lookup:** How should NeoForge’s debug profiler be used on a live server? **Why:** Bounded profiling can locate expensive ticks with less speculation. **Source:** https://docs.neoforged.net/docs/misc/debugprofiler
74. **Lookup:** What does the profiler hierarchy reveal about mod event costs? **Why:** Aggregate tick delay must be traced to a specific path. **Source:** https://docs.neoforged.net/docs/misc/debugprofiler
75. **Lookup:** How should NeoForge loader updates be staged against existing mods? **Why:** Loader fixes can change APIs or dependency resolution. **Source:** https://docs.neoforged.net/user/docs/faq
76. **Lookup:** What world backup is required before removing a NeoForge content mod? **Why:** Removed registries can invalidate blocks, entities, or saved data. **Source:** https://docs.neoforged.net/user/docs/server
77. **Lookup:** How should duplicate or embedded dependencies be diagnosed? **Why:** Jar-in-jar libraries can complicate apparent duplicate-module errors. **Source:** https://docs.neoforged.net/user/docs/faq
78. **Lookup:** Which compatibility claims require confirmation from each mod author? **Why:** Loader compatibility labels may not cover every release combination. **Source:** https://docs.neoforged.net/user/docs/faq
79. **Lookup:** What rollback boundary should accompany a NeoForge upgrade? **Why:** Restoring only the loader can leave migrated world state behind. **Source:** https://docs.neoforged.net/user/docs/server
80. **Lookup:** Which smoke tests establish a viable NeoForge server candidate? **Why:** Startup success does not prove client handshake or persistent state. **Source:** https://docs.neoforged.net/user/docs/server
### 81. Fabric and Quilt
81. **Lookup:** Which Fabric Loader version supports the target Minecraft release? **Why:** Loader, game, mappings, and mods have separate compatibility axes. **Source:** https://fabricmc.net/use/server/
82. **Lookup:** Should the Fabric executable server launcher or generated launcher be used? **Why:** The official workflows differ in packaging and update behavior. **Source:** https://fabricmc.net/use/server/
83. **Lookup:** How should Fabric Loader installation be automated reproducibly? **Why:** Unpinned installer defaults can change future deployments. **Source:** https://wiki.fabricmc.net/player:tutorials:install_server
84. **Lookup:** Is Fabric API required by the selected server-side mods? **Why:** Loader installation alone does not provide common mod APIs. **Source:** https://docs.fabricmc.net/players/installing-fabric
85. **Lookup:** How should Fabric dependency constraints be read from mod metadata? **Why:** Loader errors often identify exact missing or conflicting versions. **Source:** https://wiki.fabricmc.net/documentation:fabric_loader
86. **Lookup:** When are Fabric dependency overrides appropriate? **Why:** Overrides can bypass safeguards and create unsupported combinations. **Source:** https://wiki.fabricmc.net/documentation:fabric_loader#dependency_overrides
87. **Lookup:** How can Fabric client-only mods be identified? **Why:** Environment-specific entrypoints may fail on dedicated servers. **Source:** https://wiki.fabricmc.net/tutorial:side
88. **Lookup:** Which Fabric mods are server-only and need no client installation? **Why:** Server-only optimization can reduce client pack complexity. **Source:** https://wiki.fabricmc.net/tutorial:side
89. **Lookup:** What Fabric crash-report fields identify the failing mod or mixin? **Why:** The initial exception is often more useful than the final crash line. **Source:** https://docs.fabricmc.net/players/troubleshooting/crash-reports
90. **Lookup:** How should Fabric Loader updates be tested independently of mod updates? **Why:** Changing one axis at a time improves fault isolation. **Source:** https://fabricmc.net/develop/
91. **Lookup:** Which Quilt Loader release supports the chosen Minecraft version? **Why:** Quilt compatibility must be pinned like any other loader. **Source:** https://quiltmc.org/en/install/server/
92. **Lookup:** What is Quilt’s supported dedicated-server installation procedure? **Why:** Official launcher arguments should replace guessed Forge/Fabric patterns. **Source:** https://quiltmc.org/en/install/server/
93. **Lookup:** Which Java runtime does the selected Quilt/Minecraft combination require? **Why:** Loader startup cannot compensate for an unsupported JVM. **Source:** https://quiltmc.org/en/install/server/
94. **Lookup:** When can Fabric mods run under Quilt Loader? **Why:** Compatibility is broad but not universal across APIs and versions. **Source:** https://quiltmc.org/en/
95. **Lookup:** Which Quilt Standard Libraries are required by the chosen mods? **Why:** Loader and library installation are separate decisions. **Source:** https://quiltmc.org/en/install/
96. **Lookup:** How should Quilt’s generated launcher files be preserved during updates? **Why:** Reinstallation can overwrite operator-maintained startup assumptions. **Source:** https://quiltmc.org/en/install/server/
97. **Lookup:** How can Quilt-side dependency conflicts be distinguished from mod bugs? **Why:** Resolution failures happen before most mod code executes. **Source:** https://quiltmc.org/en/install/server/
98. **Lookup:** Where should Quilt loader logs and crash reports be collected? **Why:** Support requests need exact loader and mod metadata. **Source:** https://quiltmc.org/en/install/server/
99. **Lookup:** How should a Fabric-to-Quilt migration be staged? **Why:** Compatibility claims need testing against the complete mod set and world. **Source:** https://quiltmc.org/en/install/server/
100. **Lookup:** What rollback proves a Quilt trial did not mutate production irreversibly? **Why:** Loader trials may trigger mod data migrations during world load. **Source:** https://quiltmc.org/en/install/server/
### 101. Modpack formats and distribution
101. **Lookup:** Is an official server pack available for the selected modpack version? **Why:** Client exports may include unsuitable files and omit server requirements. **Source:** https://support.curseforge.com/en/support/solutions/articles/9000196984-installing-minecraft-modpacks
102. **Lookup:** Which Minecraft, loader, and pack versions form the release identity? **Why:** A pack name alone is insufficient for reproducible deployment. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth
103. **Lookup:** Which files belong only on clients? **Why:** Shipping shaders, menus, and client mods to servers can cause failures. **Source:** https://docs.minecraftforge.net/en/latest/concepts/sides/
104. **Lookup:** Which server-only mods should be added outside the published pack? **Why:** Operational additions must be documented and compatibility-tested. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth
105. **Lookup:** How should pack overrides be merged without deleting server-generated state? **Why:** Blind extraction can overwrite configs, scripts, or worlds. **Source:** https://packwiz.infra.link/tutorials/creating/getting-started/
106. **Lookup:** How should mod file hashes and download origins be recorded? **Why:** Provenance supports reproducibility and incident response. **Source:** https://docs.modrinth.com/api/operations/versionfromhash/
107. **Lookup:** How can unavailable or externally hosted pack files be resolved legally? **Why:** Distribution rules may prohibit automatic redistribution. **Source:** https://support.curseforge.com/en/support/solutions/articles/9000196904-creating-a-custom-profile
108. **Lookup:** How should optional mods be represented for server and client roles? **Why:** Optionality affects handshake compatibility and support expectations. **Source:** https://packwiz.infra.link/tutorials/creating/getting-started/
109. **Lookup:** How should packwiz metadata be initialized and version-controlled? **Why:** Declarative metadata makes pack composition reviewable. **Source:** https://packwiz.infra.link/tutorials/creating/getting-started/
110. **Lookup:** When should `packwiz refresh` update hashes? **Why:** Stale hashes can reject legitimate configuration changes. **Source:** https://packwiz.infra.link/reference/commands/packwiz/refresh/
111. **Lookup:** How should CurseForge and Modrinth dependencies be reconciled? **Why:** The same mod may have differing identifiers, versions, or availability. **Source:** https://docs.modrinth.com/api/operations/getdependencies/
112. **Lookup:** Which default configs must be copied into existing worlds? **Why:** Default configuration directories may apply only to new worlds. **Source:** https://docs.minecraftforge.net/en/latest/misc/config/
113. **Lookup:** How should scripted recipes and quests be regression-tested? **Why:** A pack can launch while progression remains broken. **Source:** https://docs.feed-the-beast.com/docs/marketplace/Addons/quests/
114. **Lookup:** What data belongs in a modpack release manifest? **Why:** Operators need loader, mods, configs, scripts, and provenance in one record. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth
115. **Lookup:** How should locally modified configs be diffed against a pack update? **Why:** Updates may silently reset balancing or operational settings. **Source:** https://packwiz.infra.link/reference/commands/packwiz/refresh/
116. **Lookup:** Which removed mods leave blocks, entities, dimensions, or capabilities behind? **Why:** Removal can damage worlds even when startup succeeds. **Source:** https://docs.minecraftforge.net/en/latest/datastorage/saveddata/
117. **Lookup:** How should a pack’s required client distribution be communicated? **Why:** Players need the exact build to avoid handshake mismatches. **Source:** https://support.curseforge.com/en/support/solutions/articles/9000196984-installing-minecraft-modpacks
118. **Lookup:** What constitutes a clean-room pack installation test? **Why:** Existing caches can hide missing files or dependencies. **Source:** https://prismlauncher.org/wiki/getting-started/download-mods/
119. **Lookup:** How should modpack release channels distinguish stable, beta, and hotfix builds? **Why:** Ambiguous channels cause accidental production upgrades. **Source:** https://docs.modrinth.com/api/operations/getprojectversions/
120. **Lookup:** Which gameplay scenarios must pass before accepting a pack update? **Why:** Startup tests miss dimensions, automation, recipes, and progression. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth
### 121. Java and JVM
121. **Lookup:** Which JDK vendor and build will be standardized for the server? **Why:** Consistency reduces runtime-specific differences during diagnosis. **Source:** https://adoptium.net/installation/
122. **Lookup:** Is a JRE sufficient, or are JDK diagnostic tools required? **Why:** `jcmd`, JFR, and related tools may be needed in production. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html
123. **Lookup:** How should the Java executable path be pinned in services or eggs? **Why:** PATH changes can silently switch runtime versions. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
124. **Lookup:** What are the minimum and maximum heap requirements for the pack? **Why:** Too little heap crashes; excessive heap can worsen pauses and host pressure. **Source:** https://docs.oracle.com/en/java/javase/21/gctuning/introduction-garbage-collection-tuning.html
125. **Lookup:** How much memory must remain outside the Java heap? **Why:** Metaspace, threads, buffers, native libraries, and the OS need capacity. **Source:** https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html
126. **Lookup:** Should `-Xms` equal `-Xmx` for this deployment model? **Why:** The choice affects reservation, elasticity, and container behavior. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
127. **Lookup:** Which collector is the runtime default? **Why:** Tuning guidance must start from actual JVM behavior. **Source:** https://docs.oracle.com/en/java/javase/21/gctuning/introduction-garbage-collection-tuning.html
128. **Lookup:** When is G1 tuning justified beyond its defaults? **Why:** Cargo-cult flag sets may regress newer Java releases. **Source:** https://docs.oracle.com/en/java/javase/21/gctuning/garbage-first-garbage-collector-tuning.html
129. **Lookup:** What pause and throughput goals should guide GC evaluation? **Why:** Heap tuning requires measurable objectives rather than folklore. **Source:** https://docs.oracle.com/en/java/javase/21/gctuning/introduction-garbage-collection-tuning.html
130. **Lookup:** How should GC logging be enabled and retained? **Why:** Allocation pressure and pauses require time-correlated evidence. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
131. **Lookup:** How should an out-of-memory heap dump be configured securely? **Why:** Dumps aid diagnosis but may contain sensitive server data. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
132. **Lookup:** How should native-memory exhaustion be distinguished from heap exhaustion? **Why:** Increasing `-Xmx` can worsen native-memory failures. **Source:** https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html
133. **Lookup:** How should `jcmd` collect class, heap, thread, and VM information? **Why:** One supported interface can gather multiple low-level diagnostics. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html
134. **Lookup:** When should `jstack` be used for a suspected deadlock or stall? **Why:** Thread states can distinguish blocking from slow tick work. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/jstack.html
135. **Lookup:** When should `jmap` be avoided on a live server? **Why:** Some heap operations can be disruptive. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/jmap.html
136. **Lookup:** How should Java Flight Recorder be enabled for bounded captures? **Why:** JFR provides broad evidence with controllable overhead. **Source:** https://docs.oracle.com/en/java/javase/21/jfapi/flight-recorder-api-programmers-guide.pdf
137. **Lookup:** Which JVM flags are obsolete or removed in the target Java version? **Why:** Old modpack scripts may prevent startup after runtime upgrades. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
138. **Lookup:** How should container memory detection be confirmed? **Why:** JVM ergonomics must respect Pterodactyl or Docker limits. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html
139. **Lookup:** What Java update cadence balances security and pack compatibility? **Why:** Patch releases fix vulnerabilities but still require regression tests. **Source:** https://www.oracle.com/java/technologies/java-se-support-roadmap.html
140. **Lookup:** What evidence qualifies a Java-version migration? **Why:** Startup, load, GC, mods, and persistence all require comparison. **Source:** https://www.oracle.com/java/technologies/java-se-support-roadmap.html
### 141. Performance and tick health
141. **Lookup:** What are the baseline TPS and MSPT under representative load? **Why:** Optimization needs a reproducible starting point. **Source:** https://spark.lucko.me/docs/guides/TPS-and-MSPT
142. **Lookup:** How should TPS and MSPT be interpreted together? **Why:** TPS can remain capped while tick headroom deteriorates. **Source:** https://spark.lucko.me/docs/guides/TPS-and-MSPT
143. **Lookup:** Which phases make up Minecraft’s server tick loop? **Why:** Lag sources differ across tasks, entities, chunks, and networking. **Source:** https://spark.lucko.me/docs/guides/The-tick-loop
144. **Lookup:** How should a spark profile be captured during an actual lag event? **Why:** Idle profiles rarely reveal intermittent bottlenecks. **Source:** https://spark.lucko.me/docs/guides/Finding-lag-spikes
145. **Lookup:** What sampling duration balances representativeness and noise? **Why:** Very short or broad profiles can misidentify hotspots. **Source:** https://spark.lucko.me/docs/
146. **Lookup:** How should spark call trees be attributed to mods? **Why:** Shared libraries and Minecraft code can obscure ownership. **Source:** https://spark.lucko.me/docs/
147. **Lookup:** How should recurring lag spikes be correlated with scheduled work? **Why:** Saves, backups, pregeneration, and restarts may create periodic stalls. **Source:** https://spark.lucko.me/docs/guides/Finding-lag-spikes
148. **Lookup:** Which dimensions or chunk regions account for abnormal tick time? **Why:** Localized machines or entities may dominate global performance. **Source:** https://spark.lucko.me/docs/
149. **Lookup:** Which entity types and block entities consume the most tick time? **Why:** Targeted mitigation preserves gameplay better than broad restrictions. **Source:** https://spark.lucko.me/docs/
150. **Lookup:** How should forced chunks and chunk loaders be budgeted? **Why:** Permanently ticking areas consume resources without active players. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Chunks/claiming-loading
151. **Lookup:** Should the world be pregenerated before public launch? **Why:** Pregeneration moves expensive terrain generation out of peak play. **Source:** https://github.com/pop4959/Chunky/wiki
152. **Lookup:** What pregeneration radius matches exploration and disk budgets? **Why:** Excessive generation wastes storage and maintenance time. **Source:** https://github.com/pop4959/Chunky/wiki
153. **Lookup:** How should pregeneration be throttled and monitored? **Why:** Unbounded generation can starve players or trigger watchdogs. **Source:** https://github.com/pop4959/Chunky/wiki
154. **Lookup:** Which view and simulation distances meet the player-count target? **Why:** Both settings strongly influence chunk and entity work. **Source:** https://minecraft.wiki/w/Server.properties
155. **Lookup:** What CPU metric reflects Minecraft’s main-thread constraint? **Why:** Low aggregate utilization can coexist with one saturated core. **Source:** https://prometheus.io/docs/guides/node-exporter/
156. **Lookup:** How should CPU steal time be detected on virtual hosts? **Why:** Host contention can mimic mod or JVM lag. **Source:** https://prometheus.io/docs/guides/node-exporter/
157. **Lookup:** How should disk latency be correlated with saves and chunk loading? **Why:** Storage stalls can freeze the tick thread indirectly. **Source:** https://prometheus.io/docs/guides/node-exporter/
158. **Lookup:** Which memory trend indicates a leak rather than normal caching? **Why:** Heap occupancy must be evaluated across full GC cycles. **Source:** https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html
159. **Lookup:** What player-concurrency test represents expected production behavior? **Why:** Synthetic idle clients do not reproduce machines, travel, or combat. **Source:** https://spark.lucko.me/docs/
160. **Lookup:** Which performance regression thresholds should block a release? **Why:** Explicit limits turn profiling into a repeatable gate. **Source:** https://spark.lucko.me/docs/guides/TPS-and-MSPT
### 161. Networking and DNS
161. **Lookup:** Which interface and port should the Minecraft server bind? **Why:** Incorrect binding can expose services or block expected traffic. **Source:** https://minecraft.wiki/w/Server.properties
162. **Lookup:** How should host, cloud, and container firewalls divide responsibility? **Why:** Multiple filtering layers can conflict or leave unintended access. **Source:** https://documentation.ubuntu.com/server/how-to/security/firewalls/
163. **Lookup:** How should Docker port publishing be configured for Minecraft TCP traffic? **Why:** Container listeners are not automatically reachable from clients. **Source:** https://docs.docker.com/engine/network/
164. **Lookup:** Which ports must remain private for RCON and query services? **Why:** Management protocols should not inherit public game exposure. **Source:** https://minecraft.wiki/w/Server.properties
165. **Lookup:** How should an A or AAAA record point players to the server? **Why:** Correct address records are the foundation for a stable hostname. **Source:** https://developers.cloudflare.com/dns/manage-dns-records/how-to/create-dns-records/
166. **Lookup:** How should a Minecraft SRV record encode service, priority, weight, and port? **Why:** SRV permits a friendly hostname with a non-default port. **Source:** https://www.rfc-editor.org/rfc/rfc2782
167. **Lookup:** Which DNS TTL supports planned migrations without excessive query load? **Why:** Cached records determine cutover and rollback speed. **Source:** https://developers.cloudflare.com/dns/manage-dns-records/how-to/create-dns-records/
168. **Lookup:** Should the Minecraft DNS record be proxied by the DNS provider? **Why:** Ordinary HTTP proxying does not carry arbitrary Minecraft TCP traffic. **Source:** https://developers.cloudflare.com/dns/manage-dns-records/reference/proxied-dns-records/
169. **Lookup:** How should IPv4 and IPv6 reachability be tested independently? **Why:** Partial dual-stack failures can affect only some players. **Source:** https://documentation.ubuntu.com/server/how-to/networking/
170. **Lookup:** How should NAT port forwarding be validated from outside the LAN? **Why:** Internal loopback tests may not represent public reachability. **Source:** https://documentation.ubuntu.com/server/how-to/networking/
171. **Lookup:** What MTU or fragmentation symptoms can disrupt joins or mod synchronization? **Why:** Large modded handshakes can expose path-specific network problems. **Source:** https://docs.docker.com/engine/network/
172. **Lookup:** When is a Velocity proxy compatible with the selected modded server? **Why:** Proxy support varies by loader, mods, and forwarding mode. **Source:** https://docs.papermc.io/velocity/server-compatibility/
173. **Lookup:** Which Velocity player-information forwarding mode should be used? **Why:** Incorrect forwarding can break identity and weaken authentication. **Source:** https://docs.papermc.io/velocity/configuration/
174. **Lookup:** How should backend servers be firewalled behind a proxy? **Why:** Direct backend access can bypass proxy authentication and policy. **Source:** https://docs.papermc.io/velocity/security/
175. **Lookup:** How should proxy secrets be generated, stored, and rotated? **Why:** Forwarding secrets protect trusted identity metadata. **Source:** https://docs.papermc.io/velocity/player-information-forwarding/
176. **Lookup:** How should `online-mode` be configured with and without a proxy? **Why:** Incorrect settings can enable impersonation or block legitimate users. **Source:** https://minecraft.wiki/w/Server.properties
177. **Lookup:** How should connection timeouts be separated from server tick stalls? **Why:** Similar player symptoms can originate in different layers. **Source:** https://spark.lucko.me/docs/guides/TPS-and-MSPT
178. **Lookup:** Which packet-loss and latency measurements should accompany player reports? **Why:** Geographic or ISP-specific issues need path evidence. **Source:** https://documentation.ubuntu.com/server/how-to/networking/
179. **Lookup:** How should a host migration preserve DNS and proxy rollback options? **Why:** Low-risk cutovers require both endpoints to remain controllable. **Source:** https://developers.cloudflare.com/dns/manage-dns-records/how-to/create-dns-records/
180. **Lookup:** What external tests prove game, DNS, IPv4, IPv6, and proxy reachability? **Why:** Host-local checks cannot establish the player experience. **Source:** https://docs.papermc.io/velocity/configuration/
### 181. Security and access control
181. **Lookup:** Which Minecraft EULA and usage requirements affect monetization or access? **Why:** Server policy must remain within Mojang’s terms. **Source:** https://www.minecraft.net/en-us/eula
182. **Lookup:** Has the runtime and server been assessed against Minecraft’s Log4j guidance? **Why:** Old servers and bundled libraries may remain vulnerable. **Source:** https://www.minecraft.net/en-us/article/important-message--security-vulnerability-java-edition
183. **Lookup:** How should server files be owned and permissioned? **Why:** Broad write access enables tampering with mods, configs, and worlds. **Source:** https://documentation.ubuntu.com/server/how-to/security/openssh-server/
184. **Lookup:** Should the server or Wings process ever run as root? **Why:** Root execution greatly increases compromise impact. **Source:** https://docs.docker.com/engine/security/rootless/
185. **Lookup:** Can containers run with reduced privileges or rootless Docker? **Why:** Container isolation is weaker when the daemon or workload is privileged. **Source:** https://docs.docker.com/engine/security/rootless/
186. **Lookup:** Which inbound firewall rules are strictly required? **Why:** Default-deny filtering reduces exposed attack surface. **Source:** https://documentation.ubuntu.com/server/how-to/security/firewalls/
187. **Lookup:** How should SSH password login and root login be restricted? **Why:** Administrative shell access is a primary compromise path. **Source:** https://documentation.ubuntu.com/server/how-to/security/openssh-server/
188. **Lookup:** How should administrator SSH keys be issued and revoked? **Why:** Individual keys provide accountable, removable access. **Source:** https://documentation.ubuntu.com/server/how-to/security/openssh-server/
189. **Lookup:** Should automated login-abuse blocking be deployed? **Why:** Repeated authentication attacks create risk and log noise. **Source:** https://manpages.ubuntu.com/manpages/noble/en/man1/fail2ban-client.1.html
190. **Lookup:** How should Pterodactyl administrator and user roles be minimized? **Why:** Panel permissions can authorize console, file, backup, and power actions. **Source:** https://pterodactyl.io/panel/1.0/getting_started.html
191. **Lookup:** How should Panel, database, Redis, Wings, and S3 credentials be stored? **Why:** Credential reuse or disclosure can compromise every managed server. **Source:** https://pterodactyl.io/panel/1.0/additional_configuration.html
192. **Lookup:** Which TLS endpoints require automatic renewal monitoring? **Why:** Expired certificates can disable both administration and node control. **Source:** https://pterodactyl.io/wings/1.0/configuration.html
193. **Lookup:** How should downloaded mod JAR provenance be established? **Why:** Mods execute arbitrary code with the server account’s privileges. **Source:** https://docs.modrinth.com/api/operations/versionfromhash/
194. **Lookup:** How should suspicious mod updates be quarantined before production? **Why:** Popularity and familiar filenames do not prove artifact safety. **Source:** https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html
195. **Lookup:** How should mod and loader hashes be retained for incident response? **Why:** Historical artifact identity supports compromise analysis. **Source:** https://docs.modrinth.com/api/operations/versionsfromhashes/
196. **Lookup:** How should RCON be isolated and its password rotated? **Why:** RCON grants powerful remote command execution. **Source:** https://minecraft.wiki/w/Server.properties
197. **Lookup:** Should query protocol exposure be disabled when unused? **Why:** Unnecessary listeners increase enumeration and abuse opportunities. **Source:** https://minecraft.wiki/w/Server.properties
198. **Lookup:** How should operators secure their Microsoft accounts with MFA? **Why:** Compromised privileged player accounts can abuse in-game authority. **Source:** https://support.microsoft.com/en-us/account-billing/how-to-use-two-step-verification-with-your-microsoft-account-c7910146-672f-01e9-50a0-93b4585e7eb4
199. **Lookup:** Which logs must be protected from unauthorized deletion or alteration? **Why:** Incident reconstruction depends on trustworthy audit evidence. **Source:** https://docs.docker.com/engine/logging/
200. **Lookup:** What containment procedure applies to a suspected malicious mod? **Why:** Operators need a defined path for isolation, evidence preservation, and recovery. **Source:** https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html
### 201. Backups and disaster recovery
201. **Lookup:** Which server files and databases belong in the backup scope? **Why:** Worlds alone omit configs, player policy, panel state, and credentials. **Source:** https://restic.readthedocs.io/en/stable/010_introduction.html
202. **Lookup:** How should the server quiesce world writes before a backup? **Why:** Copying actively changing region files may produce inconsistent snapshots. **Source:** https://minecraft.wiki/w/Commands/save
203. **Lookup:** When are filesystem snapshots sufficient for crash consistency? **Why:** Snapshot atomicity does not guarantee application-level consistency. **Source:** https://openzfs.github.io/openzfs-docs/man/master/8/zfs-snapshot.8.html
204. **Lookup:** Should backups use full, incremental, or content-addressed storage? **Why:** The design affects speed, retention, and corruption exposure. **Source:** https://restic.readthedocs.io/en/stable/010_introduction.html
205. **Lookup:** How frequently should worlds be backed up? **Why:** Frequency defines the maximum expected data-loss window. **Source:** https://restic.readthedocs.io/en/stable/060_forget.html
206. **Lookup:** What recovery point and recovery time objectives are required? **Why:** Backup design must follow explicit loss and downtime tolerances. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
207. **Lookup:** How should backup retention cover hourly, daily, and pre-upgrade states? **Why:** Different failures are discovered on different timescales. **Source:** https://restic.readthedocs.io/en/stable/060_forget.html
208. **Lookup:** Where should off-host backup copies be stored? **Why:** Same-host backups do not survive disk or host loss. **Source:** https://rclone.org/docs/
209. **Lookup:** Should object lock or immutability protect remote backups? **Why:** Compromised credentials or ransomware can delete ordinary copies. **Source:** https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html
210. **Lookup:** How should backup repositories be encrypted? **Why:** Worlds, logs, configs, and player data may be sensitive. **Source:** https://restic.readthedocs.io/en/stable/070_encryption.html
211. **Lookup:** Where should repository passwords and recovery keys be escrowed? **Why:** Encrypted backups are useless if all credentials are lost. **Source:** https://restic.readthedocs.io/en/stable/070_encryption.html
212. **Lookup:** How should repository integrity checks be scheduled? **Why:** Successful upload does not prove stored data remains readable. **Source:** https://restic.readthedocs.io/en/stable/045_working_with_repos.html
213. **Lookup:** How should incomplete or interrupted snapshots be detected? **Why:** Automation may report success before all data reaches storage. **Source:** https://restic.readthedocs.io/en/stable/045_working_with_repos.html
214. **Lookup:** How should a single world or dimension be restored safely? **Why:** Partial restoration can create cross-file version inconsistency. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
215. **Lookup:** How should individual player data be restored without reverting everyone? **Why:** Granular recovery reduces collateral rollback. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
216. **Lookup:** How should Pterodactyl backups be exported beyond Panel’s storage domain? **Why:** Panel access or metadata loss can otherwise block recovery. **Source:** https://pterodactyl.io/panel/1.0/additional_configuration.html
217. **Lookup:** How should the Pterodactyl database and configuration be backed up? **Why:** Server archives alone cannot reconstruct the management plane. **Source:** https://pterodactyl.io/panel/1.0/additional_configuration.html
218. **Lookup:** What restore test should be performed on an isolated host? **Why:** A real boot-and-join test validates more than archive extraction. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
219. **Lookup:** How should backup duration and failure alerts be monitored? **Why:** Quietly failing backups create false confidence. **Source:** https://grafana.com/docs/grafana/latest/alerting/
220. **Lookup:** What disaster-recovery runbook rebuilds host, runtime, loader, pack, and world? **Why:** Recovery requires dependencies and ordering beyond the saved data. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
### 221. Observability and troubleshooting
221. **Lookup:** Which host metrics should be collected continuously? **Why:** CPU, memory, disk, and network evidence separates host from game faults. **Source:** https://prometheus.io/docs/guides/node-exporter/
222. **Lookup:** Which JVM metrics should accompany host metrics? **Why:** Heap, GC, threads, and classes reveal runtime pressure. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html
223. **Lookup:** Which Minecraft metrics should be retained over time? **Why:** TPS, MSPT, players, chunks, and entities show workload changes. **Source:** https://spark.lucko.me/docs/
224. **Lookup:** How should server logs be centralized and retained? **Why:** Local rotation or container deletion can erase diagnostic history. **Source:** https://docs.docker.com/engine/logging/
225. **Lookup:** How should logs be correlated across Panel, Wings, Docker, Java, and Minecraft? **Why:** Cross-layer failures rarely appear completely in one log. **Source:** https://pterodactyl.io/panel/1.0/troubleshooting.html
226. **Lookup:** Which alerts indicate imminent disk exhaustion? **Why:** Full disks can stop saves, logs, backups, and container operations. **Source:** https://grafana.com/docs/grafana/latest/alerting/
227. **Lookup:** Which alerts distinguish high heap use from host memory pressure? **Why:** The responses differ and may conflict. **Source:** https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html
228. **Lookup:** How should sustained low TPS be alerted without paging on short spikes? **Why:** Alert windows must match player-impact duration. **Source:** https://spark.lucko.me/docs/guides/TPS-and-MSPT
229. **Lookup:** What evidence should accompany an automatic crash-loop alert? **Why:** Exit code, logs, heap state, and recent changes speed triage. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
230. **Lookup:** How should startup failures be classified by Java, loader, mod, or world phase? **Why:** Phase classification narrows the diagnostic search. **Source:** https://docs.fabricmc.net/players/troubleshooting/crash-reports
231. **Lookup:** How should “missing dependency” errors be resolved without forcing versions? **Why:** Bypassing loader constraints can produce deeper corruption. **Source:** https://wiki.fabricmc.net/documentation:fabric_loader
232. **Lookup:** How should mixin failures be traced to the owning mod? **Why:** The visible target class may not identify the responsible artifact. **Source:** https://docs.fabricmc.net/players/troubleshooting/crash-reports
233. **Lookup:** How should registry mismatch disconnects be diagnosed? **Why:** Client and server mod sets may differ despite matching pack names. **Source:** https://docs.minecraftforge.net/en/latest/networking/
234. **Lookup:** How should a ticking-entity crash be isolated without deleting excess world data? **Why:** Broad region deletion causes avoidable player loss. **Source:** https://docs.feed-the-beast.com/docs/tags/ticking-entities
235. **Lookup:** How should a watchdog crash be distinguished from deadlock or extreme tick load? **Why:** Each condition requires different evidence and remediation. **Source:** https://docs.oracle.com/en/java/javase/21/docs/specs/man/jstack.html
236. **Lookup:** How should a suspected memory leak be measured across multiple GC cycles? **Why:** One high-memory snapshot cannot establish a leak. **Source:** https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html
237. **Lookup:** How should intermittent lag be captured with spark and JFR together? **Why:** Game-level and JVM-level evidence provide complementary views. **Source:** https://spark.lucko.me/docs/guides/Finding-lag-spikes
238. **Lookup:** How should connection failures be separated into DNS, TCP, authentication, and handshake stages? **Why:** “Cannot connect” describes several unrelated failure classes. **Source:** https://docs.feed-the-beast.com/docs/tags/connection-issues
239. **Lookup:** What minimal diagnostic bundle should players submit? **Why:** Version, loader, logs, crash report, and timing reduce back-and-forth. **Source:** https://docs.fabricmc.net/players/troubleshooting/crash-reports
240. **Lookup:** Which incidents should be checked against Mojang’s bug tracker before local changes? **Why:** Known upstream regressions may already have authoritative status. **Source:** https://bugs.mojang.com/projects/MC
### 241. Upgrades and migrations
241. **Lookup:** What exact source and target versions define the upgrade? **Why:** “Update the server” is not a reproducible change description. **Source:** https://www.minecraft.net/en-us/download/server
242. **Lookup:** Which Minecraft release notes describe world-format or behavior changes? **Why:** Vanilla changes can affect mods and stored data. **Source:** https://www.minecraft.net/en-us/articles
243. **Lookup:** Which Java version changes are required by the target Minecraft release? **Why:** Loader upgrades may fail before mods are evaluated. **Source:** https://docs.fabricmc.net/players/installing-java
244. **Lookup:** Which loader build is approved by the target modpack release? **Why:** Independently selecting “latest” may violate pack constraints. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth
245. **Lookup:** Which mods were added, removed, or changed between releases? **Why:** A complete diff identifies migration and rollback risks. **Source:** https://docs.modrinth.com/api/operations/getprojectversions/
246. **Lookup:** Which configuration defaults changed between pack versions? **Why:** Existing configs may suppress fixes or preserve obsolete values. **Source:** https://packwiz.infra.link/reference/commands/packwiz/refresh/
247. **Lookup:** Which mods perform irreversible world-data migrations on load? **Why:** Opening production data may eliminate simple downgrade paths. **Source:** https://docs.minecraftforge.net/en/latest/datastorage/saveddata/
248. **Lookup:** What pre-upgrade backup and snapshot must be retained? **Why:** Rollback requires state from immediately before migration. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
249. **Lookup:** How should the upgrade be rehearsed on a restored world copy? **Why:** Real world state reveals issues absent from a new-world test. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
250. **Lookup:** How should a Forge loader update be isolated from mod changes? **Why:** Smaller change sets make regressions attributable. **Source:** https://files.minecraftforge.net/net/minecraftforge/forge/
251. **Lookup:** How should a Forge-to-NeoForge migration be qualified? **Why:** Compatibility depends on Minecraft generation and individual mods. **Source:** https://docs.neoforged.net/user/docs/faq
252. **Lookup:** How should a Fabric Loader update be tested? **Why:** Loader changes can alter dependency resolution and mixin behavior. **Source:** https://fabricmc.net/develop/
253. **Lookup:** How should a Fabric-to-Quilt migration be rolled back? **Why:** Loader compatibility does not guarantee unchanged persisted data. **Source:** https://quiltmc.org/en/install/server/
254. **Lookup:** How should Pterodactyl Panel and Wings upgrades be coordinated? **Why:** Version skew can disrupt node control. **Source:** https://pterodactyl.io/panel/1.0/updating.html
255. **Lookup:** How should an egg update be separated from a server software update? **Why:** Simultaneous control-plane and game changes obscure failures. **Source:** https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html
256. **Lookup:** How should a standalone server migrate into Pterodactyl? **Why:** Ownership, paths, startup commands, ports, and limits all change. **Source:** https://pterodactyl.io/community/games/minecraft.html
257. **Lookup:** How should a Pterodactyl server migrate back to standalone operation? **Why:** Portability requires reconstructing runtime assumptions outside the egg. **Source:** https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html
258. **Lookup:** How should worlds migrate between hosts with minimal downtime? **Why:** Final synchronization and DNS timing determine consistency. **Source:** https://rclone.org/docs/
259. **Lookup:** What post-upgrade tests cover joins, dimensions, recipes, machines, and saves? **Why:** Broad functional testing catches failures beyond process health. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth
260. **Lookup:** What objective rollback trigger should stop an upgrade? **Why:** Predetermined thresholds prevent risky improvisation during incidents. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
### 261. Automation and infrastructure
261. **Lookup:** Which server state should be declarative and which must remain runtime-managed? **Why:** Automation must not overwrite worlds or generated state. **Source:** https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_intro.html
262. **Lookup:** How should host packages, users, directories, and permissions be automated? **Why:** Idempotent provisioning reduces configuration drift. **Source:** https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_intro.html
263. **Lookup:** How should Java installation be pinned in configuration management? **Why:** Uncontrolled runtime upgrades can break pack compatibility. **Source:** https://adoptium.net/installation/
264. **Lookup:** How should loader and mod downloads verify versions and hashes? **Why:** Automation must fail closed on unexpected artifacts. **Source:** https://docs.modrinth.com/api/operations/versionfromhash/
265. **Lookup:** How should secrets be excluded from playbooks and repositories? **Why:** Panel, RCON, S3, and proxy credentials are high-impact. **Source:** https://docs.ansible.com/ansible/latest/vault_guide/index.html
266. **Lookup:** How should systemd units be templated per server instance? **Why:** Instance-specific paths, ports, users, and limits must remain explicit. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
267. **Lookup:** How should systemd timers schedule backups or maintenance? **Why:** Timers provide auditable execution and failure state. **Source:** https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html
268. **Lookup:** How should scheduled automation warn players before shutdown? **Why:** Maintenance should not abruptly interrupt active sessions. **Source:** https://minecraft.wiki/w/Commands/tellraw
269. **Lookup:** How should RCON automation authenticate and constrain commands? **Why:** Remote command tooling can become an administrative backdoor. **Source:** https://github.com/Tiiffi/mcrcon
270. **Lookup:** How should a containerized Minecraft image pin server type and version? **Why:** Floating defaults undermine reproducible restarts. **Source:** https://docker-minecraft-server.readthedocs.io/en/latest/
271. **Lookup:** How should persistent volumes be mapped for containerized servers? **Why:** Incorrect mounts can lose worlds when containers are replaced. **Source:** https://docker-minecraft-server.readthedocs.io/en/latest/
272. **Lookup:** Which container health check represents actual server readiness? **Why:** A running JVM may still be loading or deadlocked. **Source:** https://docker-minecraft-server.readthedocs.io/en/latest/
273. **Lookup:** How should infrastructure code provision DNS, storage, and hosts? **Why:** Declarative infrastructure makes rebuilds reviewable and repeatable. **Source:** https://developer.hashicorp.com/terraform/language
274. **Lookup:** Which resources must remain outside automatic Terraform destruction? **Why:** Worlds and backup repositories require lifecycle protection. **Source:** https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle
275. **Lookup:** How should CI validate pack metadata and duplicate mods? **Why:** Static checks can reject common packaging errors early. **Source:** https://docs.github.com/en/actions
276. **Lookup:** How should CI build a temporary server and inspect startup completion? **Why:** Clean-environment boot tests expose missing dependencies. **Source:** https://docs.github.com/en/actions
277. **Lookup:** How should automated dependency updates be grouped and reviewed? **Why:** Loader, mods, and Java should not advance without compatibility evidence. **Source:** https://docs.renovatebot.com/
278. **Lookup:** How should automation promote a tested build from staging to production? **Why:** Promotion should reuse identical artifacts rather than rebuild them. **Source:** https://docs.github.com/en/actions
279. **Lookup:** How should failed automation preserve logs and avoid partial deployment? **Why:** Interrupted updates can leave mixed files or unusable launch scripts. **Source:** https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_error_handling.html
280. **Lookup:** Which automated checks run after every restart or deployment? **Why:** Readiness, joins, saves, metrics, and backups need explicit confirmation. **Source:** https://docs.github.com/en/actions
### 281. Player operations and governance
281. **Lookup:** How should whitelist policy and approval be administered? **Why:** Controlled admission reduces abuse and support ambiguity. **Source:** https://minecraft.wiki/w/Commands/whitelist
282. **Lookup:** How should bans record reason, evidence, issuer, and appeal status? **Why:** Consistent records support fair and reviewable moderation. **Source:** https://minecraft.wiki/w/Commands/ban
283. **Lookup:** When should an IP ban be used instead of an account ban? **Why:** Shared or dynamic addresses create substantial collateral impact. **Source:** https://minecraft.wiki/w/Commands/ban-ip
284. **Lookup:** How should operator-level privileges be minimized? **Why:** Full operator access grants dangerous commands beyond routine moderation. **Source:** https://minecraft.wiki/w/Server.properties
285. **Lookup:** How should permissions be modeled with LuckPerms groups and inheritance? **Why:** Structured roles are easier to audit than individual grants. **Source:** https://luckperms.net/wiki/Home
286. **Lookup:** How should temporary moderator permissions expire automatically? **Why:** Time-bounded access prevents forgotten privilege accumulation. **Source:** https://luckperms.net/wiki/Home
287. **Lookup:** How should permission changes be logged and reviewed? **Why:** Administrative accountability requires a durable change trail. **Source:** https://luckperms.net/wiki/Home
288. **Lookup:** How should FTB Ranks integrate with FTB Essentials commands? **Why:** Conflicting permission layers can grant or deny unexpected actions. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Ranks/Integration/FTB%20Essentials
289. **Lookup:** Which FTB Ranks conditions should govern progression-based privileges? **Why:** Complex conditions require deterministic, testable behavior. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Ranks/Advanced%20Conditions
290. **Lookup:** How should land-claim limits be assigned per player or team? **Why:** Limits balance collaboration, fairness, and server load. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Chunks/config
291. **Lookup:** How should forced-loaded chunk allowances be governed? **Why:** Persistent loaders can consume tick and memory budgets while owners are offline. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Chunks/claiming-loading
292. **Lookup:** How should abandoned claims be transferred or removed? **Why:** Inactive ownership can block community use or progression. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Chunks/commands
293. **Lookup:** How should team membership and ownership disputes be resolved? **Why:** Shared claims and inventories require a documented authority model. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Teams/
294. **Lookup:** Which teleport, home, spawn, and back commands should players receive? **Why:** Convenience features affect balance, safety, and support load. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Essentials/Commands
295. **Lookup:** What cooldowns and warmups should apply to player commands? **Why:** Controls reduce combat escapes, spam, and automation abuse. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Essentials/Warmups_Cooldowns
296. **Lookup:** How should starter kits be versioned and granted? **Why:** Duplicate or outdated grants can distort progression. **Source:** https://docs.feed-the-beast.com/mod-docs/mods/suite/Essentials/Kits
297. **Lookup:** How should Discord chat bridging protect privacy and moderation boundaries? **Why:** Cross-platform messages expose identities and expand the moderation surface. **Source:** https://docs.discordsrv.com/
298. **Lookup:** How should maintenance announcements and status updates reach players? **Why:** Clear communication reduces surprise, reconnect storms, and support requests. **Source:** https://docs.discordsrv.com/
299. **Lookup:** How should individual player corruption be diagnosed and restored? **Why:** Targeted recovery avoids rolling back the entire community. **Source:** https://restic.readthedocs.io/en/stable/050_restore.html
300. **Lookup:** What player-facing acceptance process should precede a major pack release? **Why:** Representative gameplay feedback can expose progression and usability regressions. **Source:** https://support.modrinth.com/en/articles/8802250-modpacks-on-modrinth

## Pitfalls

- The Sol research output is a candidate lookup index, not acceptance evidence; independently fetch and verify each source used in a guide.
- The Sol run produced 300 unique questions but duplicate numbering in the raw transcript because the CLI emitted the final list twice; the matrix below is normalized to one ordered set of 300.
- Some sources are official documentation, while others are project/vendor/community references. Label source authority and version scope instead of treating all links as equivalent.
- A reachable URL is not proof that its content is current, applicable to the selected Minecraft generation, or safe for a live server.
- Do not use `latest`, unpinned mod JARs, guessed loader flags, or a pack script without inspecting its exact generated arguments.
- Do not copy credentials, signed URLs, private logs, or protected production data into the skill, citations, delegated packets, or reports.
- `running`, a clean process exit, an extracted archive, or a successful upload is not readiness. Require fresh logs, stable state, and the intended user-path check.
- Backups must be restorable and read back; an archive existing on the same host is not disaster recovery.
- For Tectonic Agents platform research beyond Minecraft server operations, load `references/tectonic-platform-research.md`; it contains 15 gap areas, 150 search queries, authoritative source groups, and a prioritized top-25 backlog.
- For large research or Codex output, use `search_files` to locate section headings and `read_file` with narrow offsets; do not load the same duplicated transcript wholesale. Treat normalized extracts as candidates and preserve source/lineage notes.
- DNS, proxy, firewall, RCON, permissions, claims, and player communications are separate operational surfaces with separate owner authority.

## Verification

Run a fresh citation and coverage check on the generated guide with `grounded-citations`, then confirm that every selected matrix item has a retrieved source, an exact target/version scope, and either quoted evidence or an explicit `[unverified]` gap; for the full index, assert that the matrix contains exactly 300 unique numbered lookup items. If Tectonic platform research is selected, verify the companion reference contains exactly 150 unique backtick-delimited search queries and 25 numbered backlog items.
