# Fresh install of an archive pack onto a generic-Java Pterodactyl egg

The install branch, as opposed to the update branch: the target has no world, no player data, and no existing pack. Different failure modes dominate, and the first one is the egg you inherit.

## 1. Recognise a fresh target before planning any transfer

A freshly created server's root listing is a placeholder, not a pack: `server.jar` of ~141 bytes, a 2-line `server.properties` carrying only `server-port`, and `eula.txt` with `eula=false`. `disk_bytes` in the low hundreds. Check `/mods`, `/config`, `/world` — on a truly empty record the daemon may answer `500 DaemonConnectionException` for directories that do not exist yet. That is absence, not an outage: do not retry it as a health probe and do not report the box as broken.

Because nothing is being replaced, there is no delta check and no live-only preservation list. What replaces them is a **completeness check after extraction** (see §6).

## 2. The inherited egg decides whether the pack can start at all

Read the rendered startup contract before transferring 900 MB:

```text
GET /api/client/servers/<sid>/startup   ->  meta.raw_startup_command, meta.startup_command, data[].attributes.env_variable
```

A generic "Minecraft Java" egg renders `java <flags> -jar {{SERVER_JARFILE}}`. A Forge 1.17+ archive pack has **no runnable root jar** — it ships `run.sh`, `user_jvm_args.txt`, and `libraries/net/minecraftforge/forge/<mc>-<forge>/unix_args.txt`. Extracting such a pack onto that egg and pressing start produces `Invalid or corrupt jarfile` (the placeholder jar) or `no main manifest attribute`, not a mod problem.

**The client API cannot change the startup command.** Confirm the surface rather than guessing:

```text
OPTIONS /servers/<sid>/startup              -> Allow: GET,HEAD
OPTIONS /servers/<sid>/startup/variable     -> Allow: PUT
OPTIONS /servers/<sid>/settings/docker-image-> Allow: PUT
OPTIONS /servers/<sid>/settings/egg         -> 404
OPTIONS /servers/<sid>/settings/startup     -> 404
```

Only egg *variables* and the docker image are writable from a user key. Editing the raw command needs the Application/Admin API or the panel's admin UI, i.e. the owner.

## 3. Preferred fix: a bootstrap `server.jar` (no admin needed)

Keep the egg untouched and give it a `server.jar` that simply re-executes the pack's own launcher contract. Compile with the same Java major the pack targets (17 for 1.18–1.20.1 Forge):

```java
public final class HermesForgeLauncher {
    private static final String FORGE_ARGS =
            "libraries/net/minecraftforge/forge/1.20.1-47.4.20/unix_args.txt";
    public static void main(String[] args) throws Exception {
        Path root = Path.of("").toAbsolutePath();
        if (!root.resolve(FORGE_ARGS).toFile().isFile()) {
            System.err.println("[hermes-launcher] FATAL: missing " + FORGE_ARGS);
            System.exit(1);
        }
        String java = Path.of(System.getProperty("java.home"), "bin", "java").toString();
        List<String> cmd = new ArrayList<>(List.of(java, "@user_jvm_args.txt", "@" + FORGE_ARGS, "nogui"));
        cmd.addAll(Arrays.asList(args));
        Process child = new ProcessBuilder(cmd).inheritIO().start();
        Runtime.getRuntime().addShutdownHook(new Thread(child::destroy));
        System.exit(child.waitFor());
    }
}
```

`inheritIO()` is the requirement, not a nicety: the panel's console, the `stop` command, and the `Done (` readiness line all flow through the parent's stdio. A launcher that captures or re-pipes output makes a healthy server look hung.

A ready-to-compile version that discovers the `unix_args.txt` path at runtime (so it survives a Forge bump) and is a no-op on the `nogui` the egg already appends is `templates/HermesForgeLauncher.java` — copy it out and build rather than retyping the class.

Build and prove it locally before uploading:

```bash
javac -d classes HermesForgeLauncher.java
jar --create --file server.jar --main-class HermesForgeLauncher -C classes HermesForgeLauncher.class
java -jar server.jar nogui    # expect: [hermes-launcher] exec: ... then ModLauncher running / Launching target 'forgeserver'
```

`jar --describe-module` and a plain `jar tf` are not a validity check — an archive whose only entry set is wrong still lists. The proof is `ModLauncher running` and `Launching target 'forgeserver'` appearing in the child's output.

Alternative when the owner can edit the egg: set the startup command to `java ... @user_jvm_args.txt @libraries/net/minecraftforge/forge/<mc>-<forge>/unix_args.txt nogui`. Both routes are legitimate; the bootstrap jar is the one an agent can complete without owner effect authority.

## 4. Point the egg's variables at the pack

All of these matter; a default left alone silently changes behaviour:

- `CUSTOM_FLAGS` — an inherited heap flag set (`-XX:InitialHeapSize=8G` and friends) is applied *in addition* to the launcher's own `user_jvm_args.txt`. Set it to a deliberate pair (`-Xms4G -Xmx8G -Dterminal.jline=false -Dterminal.ansi=true`) rather than leaving a stale Aikar block from an unrelated egg.
- `MINECRAFT_EULA=true`.
- `ONLINE_MODE=true` for a real deployment; leave `false` only on a throwaway test box.
- `MAXPLAYERS` to the owner's slot count.
- `MINECRAFT_VERSION` / `SERVER_JARFILE` are inert when the bootstrap jar runs, but setting them keeps the panel display honest.

Java image separately: `PUT /settings/docker-image {"docker_image": "ghcr.io/pterodactyl/yolks:java_17"}`. The preflight `attributes.docker_image` shows what you inherited; a pack verified on 17 must not be started on 21/25 just because that is the default.

Also write the real `server.properties` through `POST /files/write?file=/server.properties` with `{"content": "..."}` and read it back. The placeholder file carries only `server-port`, so `level-name`, `online-mode`, `max-players`, and view distance are otherwise all engine defaults.

## 5. Transfer: one store-only zip, decompress on the node

Build **one archive, never per-file** — 5,700 small files is a bad profile over any transport. Use `zip -0` (store, no recompression — the jars are already compressed, so `-0` is faster and costs nothing), exclude local test artefacts, land it at root, and let the node unpack it:

```bash
zip -0 -q -r deploy.zip . -x 'world/*' 'logs/*' 'crash-reports/*' 'server.properties' 'server.jar'
POST /files/decompress {"root":"/","file":"deploy.zip"}
```

### Route ranking for that single archive

1. **SFTP `put` when a key is paired — preferred.** Simplest to complete autonomously, streams without hand-rolling multipart, and gives a truthful byte size on read-back. A ~915 MB archive moves at roughly 2 MB/s and finishes byte-exact:

   ```bash
   printf 'put %s /deploy.zip\nls -l /deploy.zip\nbye\n' "$LOCAL" > /tmp/put.batch
   sftp -i ~/.ssh/id_ed25519 -o BatchMode=yes -P 2022 -b /tmp/put.batch '<paneluser>.<sid>@<node>.thegamehosting.com'
   ```

   Username is `<panel-account-username>.<sid>`; the port comes from `attributes.sftp_details`. Wings accepts only the `sftp` subsystem — `ssh host '<cmd>'` fails with `exec request failed on channel 0`, so batch mode is the only option.
2. **Wings multipart stream via `POST /files/upload` → signed URL.** Works with no key. Stream the body from disk in 1 MB chunks with an explicit `Content-Length`; reading a 900 MB archive into memory to assemble the body is how the upload dies on a small staging box.

**A rejected SFTP key is a pairing state, not a broken route.** `Permission denied (password,publickey)` means the public key is not on the panel account behind that username. Ask the owner to paste the contents of `~/.ssh/id_ed25519.pub` into the panel's account → SSH Keys — never ask for or accept a panel password in chat, and never fall back to guessing a stale key file. Confirm the pairing with one `printf 'pwd\nls /\nbye' | sftp …` before starting a long transfer.

**Follow either route with a byte-size read-back of the exact filename on the node** (`ls -l /deploy.zip` over SFTP, or `/files/list`): a `200` from the wings host is not a landed file. A multipart upload killed mid-stream leaves **no partial artifact** at root — a 76%-complete stream left the directory holding only its original files — so a killed upload needs no cleanup, only a restart on the better route.

The pack's own `eula.txt` says `eula=true`; excluding `server.properties` and `server.jar` from the archive is deliberate, so neither the local test settings nor the local launcher replace what you set on the panel.

**Delete the boot-test residue from the candidate before archiving it, not after.** Running §7 inside the candidate directory writes runtime state into it — a test world, `local/`, `modernfix/`, `.mixin.out/`, `logs/`, `crash-reports/`. Excluding `world/*` and `logs/*` is not enough; the rest lands on the node and has to be removed there afterwards (`POST /files/delete {"root":"/","files":[...]}`), and a stray `local/` or `modernfix/` directory shipped to production is a needless behaviour change. Either boot-test in a copy or delete the residue and re-list the candidate before zipping.

## 6. Post-extraction completeness gate

Assert all of these in one bounded script before starting:

- root has `mods`, `config`, `kubejs`, `libraries`, `defaultconfigs`, `run.sh`, `user_jvm_args.txt`, `eula.txt`
- `/mods` jar count equals the archive's jar count exactly
- `/config` entry count is non-trivial (the pack's real count, not `>0`)
- `libraries/net/minecraftforge/forge/<mc>-<forge>/unix_args.txt` exists — the bootstrap jar hard-codes this path and fails immediately without it
- `server.jar` byte size equals the launcher jar you built

A count that matches is the fresh-install substitute for the delta check an update needs.

## 7. Local boot-test budget must exceed worldgen

A 300-second local harness on a ~400-mod pack reports `readiness=FAIL` while the server is perfectly healthy: mod loading and mixin application alone can consume 3–4 minutes before `Starting minecraft server version`, and first-boot world generation runs for minutes after that. Do not convert that timeout into a pack verdict.

Read the log for **progress stages** instead, and treat reaching a later stage as viability evidence:

```text
ModLauncher running -> Loading N mods -> Starting minecraft server version 1.20.1 -> Preparing level "<name>"
```

`Preparing level` with zero `Exception in thread "main"` / `FATAL` is a viable pack. Give the harness a budget in the 15–20 minute range when the world must actually finish generating, and keep the world dir out of the deploy archive (`level-name` on the panel generates fresh).

## 8. Adding the owner's first-party mods

The pack ships without VonixGuardian / Viscord / Vonix Server Utilities. Source and verify them separately rather than assuming the local `DEV` tree has the right lane — a checkout may hold only `1.18.2-forge` and NeoForge builds for one mod while holding `1.20.1-forge` for another. When the jars are named in the request rather than discovered, treat each as its own pinned artifact: exact filename, size, and SHA-256 before it touches `/mods`.

1. **Find a same-lane production jar.** List `/mods` of a sibling server of the same pack family and match the exact lane, ignoring `.bak` / `.working` / `-test` / `-SERVERONLY` variants. Download it through `GET /files/download?file=/mods/<name>` → signed URL, and hash it locally.

   Do not conclude a lane is missing from a truncated search. `find … -iname '*<mod>*.jar' | head -20` returns the first 20 filesystem hits, not the best ones, so a `1.20.1-forge` build can be absent from the listing while existing — filter the full output by lane (`| grep -E '1\.20\.1'`) instead of capping it, and cross-check a sibling server's live `/mods` before reporting that no matching build exists.
2. **Verify metadata before upload.** Read `META-INF/mods.toml` out of the jar: `loaderVersion = "[47,)"`, `modId = "minecraft"` `versionRange = "[1.20.1,1.21)"`, and each dependency's `mandatory` flag. Optional dependencies (`mandatory = false`, e.g. `luckperms`) do not block; a missing mandatory one does. Also check the pack really provides the mandatory deps (Architectury 9.2.14 here).
3. **Upload by SFTP into `/mods`** and read back the exact byte size for each jar.
4. **Do not clone another server's config.** `config/viscord/viscord.toml`, `viscord-preferences.json`, and `config/vonixguardian/` carry that server's Discord token, channel bindings, and moderation queue. Absent directories (`500` on the new server) mean defaults will be generated on first boot, which is the correct outcome for a fresh install. Tell the owner the mods booted with default config.
5. **Prove initialisation from the boot log**, not from jar presence: the mod-list block must list `viscord 5.2.1`, `vonix_server_utilities 2.3.0`, `vonixguardian 2.3.2`, and each mod's own line should appear (`VonixGuardian (Forge 1.20.1) loading.`, `Booting VonixGuardian v2.3.2 (db=sqlite, …)`, `Created default TOML config`).

Jars restore onto the node in seconds; the boot gate is what proves them.

## 9. Live boot gate

Start only after §6 passes, then poll `/resources` for the state transition and `/files/contents?file=/logs/latest.log` for `Done (`. A `running` state with no `Done (` is not readiness — the panel reports the container, not the JVM's progress. Grep the same log for `Invalid or corrupt jarfile`, `no main manifest attribute`, and `Exception in thread "main"` to distinguish a launcher-contract failure from a mod failure; they need opposite fixes.

**Bind every gate read to the boot it belongs to.** `latest.log` survives restarts, so a gate that reads a *downloaded* copy can be reading the previous boot — which already satisfies `Done (` and the mod init lines. The signature is a result that is internally contradictory: a readiness line present while a `db=`/version/loader assertion from the same file says something you did not deploy. Check that the log's first-line timestamp is later than your start command, and match readiness and per-mod lines by line-number order within one file. On the first deploy of this class, the stale read reported `readiness=PASS` with a `db=sqlite` line still from the previous boot; the real gate passed on the fresh log moments later.

Give the live gate the same generous budget as the local one (§7): a first boot on a 400-mod pack needs several minutes of mod loading plus first-boot worldgen before `Done (` can appear. A gate that gives up early, or a 60-second poll interval reported to the owner as 'no progress', reads as a failed deploy when nothing is wrong. When the archive and state are verifiably in place, report transfer progress and current state honestly instead of implying a stall.
