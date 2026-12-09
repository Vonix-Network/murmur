# Pre-deployment test server (full prod parity) — MANDATORY for any new mod added to a complex modpack

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

Before deploying a fork or any mod change to a live server with players, **stand up a parity test server locally** and confirm clean boot. The two prerequisites: matching Forge/NeoForge version, and matching mods + configs.

**This step is mandatory and skipping it has burned at least one big deployment.** "I tested the mod in isolation against a clean Forge install with the same MC version" is **NOT** the same thing and is not sufficient. Real prod modpacks contain runtime-hostile compatibility layers (Sinytra Connector, mixin-transmogrifier, ModernFix, FerriteCore, KotlinForForge) that aggressively rewrite class hierarchies and module graphs at boot. A mod that boots cleanly in an 80-mod test fixture can silently kill the JVM at boot under a 400-mod Sinytra Connector load with no crash report, no FML error, no JVM dump — just truncated log → wings flips to offline → looks like a phantom shutdown. Parity-testing catches this. Isolation testing does not. See `references/sinytra-connector-silent-boot-kill.md` for the canonical example (VonixGuardian v1.0.0 → Linggango / Otherworld 2026-06-29).

**When this rule fires:** any time the deployment plan includes "drop this jar into `/mods` on N production servers." The fact that the jar has its own test fixture or its own boot matrix is irrelevant. Production parity OR you are not deploying.

**For NeoForge 1.21.1 standups (different installer Maven, different dep-toml filename, plus the FTB-mods-not-on-Modrinth trap), see `references/neoforge-test-server-standup.md` — it's a verified end-to-end recipe including the Balm + FTB Ranks + FTB Library + Architectury dep stack.**

The Forge pattern below is for 1.18.2 / 1.20.1 Forge servers.

```bash
# 1. Forge installer (read the exact version off prod /run.sh or unix_args.txt first)
curl -fsSL -o forge-installer.jar \
  https://maven.minecraftforge.net/net/minecraftforge/forge/<MCVER>-<FORGEVER>/forge-<MCVER>-<FORGEVER>-installer.jar
echo eula=true > eula.txt
java -jar forge-installer.jar --installServer

# 2. Mirror prod /mods + /config + /world/serverconfig via signed downloads.
#    See scripts/mirror_prod.py packaged with this skill.

# 3. Swap your candidate jar into mods/, lower memory in user_jvm_args.txt:
echo "-Xmx6G -Xms2G -XX:+UseG1GC" > user_jvm_args.txt

# 4. server.properties: use a free port, max-players=2, online-mode=false.

# 5. Boot in background, watch for "Done (" or "Crash report" / "FAILED TO LOAD":
./run.sh nogui 2>&1 | tee boot.log
```

What "passed" means:
- `Done (Ns)! For help, type "help"` reached.
- No `Mixin apply failed` or `MODS HAVE FAILED TO LOAD`.
- New mod's own init lines present (e.g. `[brightspark.asynclocator.AsyncLocatorMod/]: Starting async-locator executor`).
- Forge `Configuration file ... is not correct. Correcting` is FINE — it means schema migration ran. Verify the new keys are added without clobbering customized ones.

Pre-existing dataset noise on prod (malformed JSON in datapacks, missing items from removed mods, advancement parse errors) will also be in the test boot. Diff them against a known-good prod boot log if uncertain — only NEW errors introduced by your candidate jar matter.

See `scripts/mirror_prod.py` for the parallel-mirror utility and `references/curseforge-modpack-resolution.md` for resolving CurseForge modpack ZIPs to direct download URLs (api.curse.tools mirror, no API key required).
