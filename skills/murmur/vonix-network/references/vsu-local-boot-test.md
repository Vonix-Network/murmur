# VSU / Architectury mod local boot-test on servercheap

Before deploying any Vonix Server Utilities (or other Architectury mod) jar to live Pterodactyl servers, **boot-test it locally against a real full modpack** — never a 2-mod stub. The full modpack surfaces classpath collisions, BOM crashes, and version-floor mismatches that a stub never will. Three real production-breaking bugs were caught this way on 2026-06-23 (BOM in mods.toml, SLF4J export collision, LuckPerms version floor) — none would have shown up in a minimal test.

## The local test server

| Fact | Value |
|---|---|
| Path | `/root/test-berk` (the HTTYD / Isle of Berk modpack — the ONLY local MC server on the host) |
| MC version / loader | **1.18.2 Forge 40.3.0** |
| Launcher | `/root/test-berk/run.sh` → `java @user_jvm_args.txt @libraries/.../forge/1.18.2-40.3.0/unix_args.txt "$@"` |
| Port / mode | 25700, `online-mode=false` (offline — fine for local rank-apply testing) |
| JVM args | `user_jvm_args.txt` = `-Xmx6G -Xms2G -XX:+UseG1GC` |

There is **no** local copy of BMC5, Stone Block 4, Linggango, OtherWorld, or Protocol Zero — `test-berk` is it. Testing the 1.18.2 Forge variant here is still high-value: it's the hardest variant (oldest API, mixin pitfalls), so a clean boot gives strong confidence the 1.19/1.20/1.21 builds are fine too.

## Java version pairing (critical)

`servercheap` has both JDKs. **MC 1.18.2 needs Java 17 — Java 21 crashes it during mod scan.** The host default may be 21, so always pin:

```bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=/usr/lib/jvm/java-17-openjdk-amd64/bin:$PATH
```

Pairing: 1.18.2/1.19.2/1.20.1 → JDK 17; 1.21.1 → JDK 21.

## Boot-test recipe

```bash
# 1. Swap in the freshly built jar (back up the old one, don't delete)
cd /root/test-berk/mods
mv vonix_server_utilities-forge-<old>.jar /tmp/vsu-<old>.jar.bak
cp /root/DEV/Vonix-Server-Utilities-Architechtury/vonix_server_utils-1.18.2-fabric-forge-template/forge/build/libs/vonix_server_utilities-forge-<new>.jar .

# 2. Ensure LuckPerms present at the RIGHT version (5.4.x for 1.18.2 — see shadow-relocation ref)
#    Always `file <jar>` after curl — a redirected URL saves HTML as .jar silently.

# 3. EULA + clear stale log
cd /root/test-berk && echo "eula=true" > eula.txt && rm -f /tmp/berk-boot.log

# 4. Boot in background with an auto-stop after the world loads, capture full log
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 PATH=/usr/lib/jvm/java-17-openjdk-amd64/bin:$PATH
timeout 300 bash -c './run.sh nogui < <(sleep 260; echo stop) > /tmp/berk-boot.log 2>&1'
```

The `< <(sleep N; echo stop)` feeds a `stop` to the server console after it's up, so the JVM exits cleanly instead of being SIGKILLed by `timeout` — you get a complete shutdown log.

## What to grep for in the boot log

```bash
grep -iE "vonix|luckperms|invalid bare|Exception in thread|ResolutionException|Missing language|Done \(" /tmp/berk-boot.log
```

- `Done (NN.NNNs)! For help, type "help"` = full successful boot.
- `Invalid bare key: ﻿modLoader` = BOM in some mod's `mods.toml` (likely VSU — see shadow-relocation ref).
- `ResolutionException: Modules ... export package X to module Y` = unrelocated bundled lib collision (relocate it).
- `Missing language javafml version [NN,) wanted by <jar>` = LuckPerms (or other) version floor exceeds the loader version — grab an older build.

## Verify a jar's mods.toml before booting (fast pre-flight)

```bash
unzip -p <jar> META-INF/mods.toml | head -c 3 | xxd   # clean=6d6f 64 (mod), BOM=efbb bf
```

## Rank-apply end-to-end proof (Tebex requirement)

Test identities: Minecraft `OGPargon` / site account `Pargon`. The operator can log into the running test server to assist ("verify together"). The full proof chain Tebex wants:
1. Rank auto-applies on join (LuckPerms group granted via VSU on login).
2. Live removal while the player is online (revoke reflects without relog).
3. Expiry removal (timed grant lapses → group removed).
4. Simulated Tebex webhook → audit row in `mc_audit` (migration 020) as proof.

## Pitfalls

- **Don't test against a stub.** Use the real `test-berk` modpack — collisions only appear with the full mod set.
- **Pin JDK 17 for 1.18.2.** Default-Java-21 crashes mod scan with cryptic stream stack traces.
- **Back up the old jar to `/tmp`, don't delete** — preserves rollback if the new build is worse.
- **`file <downloaded>.jar`** every LuckPerms/dep download — `curl -sL` on a stale URL saves an HTML 404 page as a `.jar`.
