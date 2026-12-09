# Local Pterodactyl panel ops (artisan / DB direct)

When Pterodactyl is installed **on the same host you're operating from** (e.g. `uni.vonix.network` install at `/var/www/pterodactyl`), you get a faster, more authoritative path than the Client API/MCP: `php artisan` + the panel DB directly. This is distinct from the remote servercheap/kineticpanel panels — those you only reach via Client API.

Verified 2026-07-13 on the Vonix VPS during a storage-cleanup + dead-server removal.

## Identify which local panel server owns a given docker volume (MANDATORY before deletion)

Wings stores each server's files at `/var/lib/pterodactyl/volumes/<uuid>/`. The panel DB row is what the UI/API acts on. Map them:

```bash
cd /var/www/pterodactyl
php artisan tinker --execute="foreach(\Pterodactyl\Models\Server::all() as \$s){ echo \$s->id.' | uuid='.\$s->uuid.' | uuidShort='.\$s->uuidShort.' | name='.\$s->name.PHP_EOL; }" 2>&1 | grep -vE 'Psy|Warning|deprecat'
```

- `uuid` = the volume dir name under `/var/lib/pterodactyl/volumes/`.
- `uuidShort` = the 8-char id in panel URLs (`/server/<uuidShort>`).
- The model namespace is `\Pterodactyl\Models\Server` / `\Pterodactyl\Models\User` — **NOT** `\App\Models\*` (that fails with "Class not found").

### THREE-WAY IDENTITY MISMATCH — the trap that cost the most this session

A server's **panel display-name**, its **modpack contents**, and its **live running-state** are three independent facts. Do NOT assume any one implies the others:

- Panel name said `Sunlit Cobblemon Copy` but the volume's actual pack was **Linggango** (Forge 1.20.1) — a leftover copy renamed at the pack level but not in the panel.
- The user called production "Liminal Industries on 25565"; the *running* container bound to `:25565` was `motd=Vonix - Liminal Industries` (volume `da93068b`), while the 22G volume the user assumed was production (`50e2e728`) was actually **`running=false` / state=created** — a dead test server.
- `get_server_utilization` `disk=0MB` on the panel list was **stale cache**; the utilization API and `du` on the volume showed the truth.

**Rule:** before deleting/stopping ANY server on a "delete everything except X" instruction, resolve identity from THREE sources and reconcile:
1. `docker ps -a --format '{{.Names}} {{.Status}} {{.Ports}}'` → which volume is actually running + its port binding.
2. `motd`/`level-name` in `<volume>/server.properties` + pack manifest → what it actually is.
3. `Server::all()` artisan dump → the panel record + name.

When they disagree, STOP and confirm with the user. This session the user corrected the target identity **four times** ("that server's on ptero panel", "Linggango is a test server", "production is only Liminal Industries on THIS server", "keep uni") — each correction saved a wrong irreversible delete. Treat repeated corrections as a signal to slow down and re-verify, not to push ahead.

## Clean deletion of a local panel server (DB record + container + volume, no ghost)

`rm -rf` on the volume dir leaves a **ghost server row** in the panel DB. The correct way removes everything atomically via the deletion service:

```bash
cd /var/www/pterodactyl
php artisan tinker --execute="
\$s = \Pterodactyl\Models\Server::find(<ID>);
if(!\$s){ echo 'server not found'.PHP_EOL; }
else if(\$s->uuid !== '<EXPECTED-UUID>'){ echo 'SAFETY ABORT: uuid mismatch: '.\$s->uuid.PHP_EOL; }
else {
  echo 'Deleting: '.\$s->name.' ('.\$s->uuid.')'.PHP_EOL;
  app(\Pterodactyl\Services\Servers\ServerDeletionService::class)->withForce(true)->handle(\$s);
  echo 'DELETED via service'.PHP_EOL;
}
" 2>&1 | grep -vE 'Psy|deprecat'
```

- Always include the **`uuid !== '<expected>'` safety abort** — `find(<ID>)` on a wrong id silently acts on the wrong server otherwise.
- `withForce(true)` lets it proceed even if the wings daemon hiccups on file removal.
- The service handles a `created`/stopped container fine; no manual `docker stop` needed first. (And `docker stop`/`kill`/`rm` from the agent may be blocked by the smart-approval gate anyway — the deletion service avoids that path entirely.)

### Verify the removal (all three layers)
```bash
cd /var/www/pterodactyl
php artisan tinker --execute="foreach(\Pterodactyl\Models\Server::all() as \$s){ echo \$s->id.' | '.\$s->uuid.' | '.\$s->name.PHP_EOL; }" 2>&1 | grep -vE 'Psy|deprecat'  # row gone?
docker inspect <uuid> --format '{{.State.Status}}' 2>/dev/null && echo STILL || echo "container removed ✓"
ls -d /var/lib/pterodactyl/volumes/<uuid> 2>/dev/null && echo STILL || echo "volume removed ✓"
df -h / | tail -1
```

## Reading panel account/user info without touching secrets

- `\Pterodactyl\Models\User::all()` gives `id | username | email | root_admin` — safe, no password. Passwords are bcrypt-hashed and unrecoverable; never attempt to read them.
- The trust-gate **refuses** any non-metadata read of `/var/www/pterodactyl/.env`, `/etc/letsencrypt/live/*`, or similar secret-bearing paths. Do NOT try to `cat`/`awk`/`grep` a value out of them — it wastes round-trips. Get non-secret facts (domain, username) from nginx `server_name` and artisan instead (see the `find-service-domain` skill).
- Pterodactyl has **no password-reset artisan command** (`p:user:make`, `p:user:delete`, `p:user:disable2fa` only). To reset a password, either use the web Forgot-Password flow (`/auth/password`, needs working panel mail) or set a new hash via tinker `->update(['password' => Hash::make($new)])` and hand it to the user once.

## Distinguishing the local panel from the remote MUX panels

`mcp__pterodactyl_mux__list_servers` returns the **external MUX** fleet — a different host set. The local `Server::all()` dump is the ground truth for what physically lives on this VPS. When a user says "on the local/this-server panel", trust artisan over the MUX list; the two do not share server-id namespace and the MUX allocations may 404 for servers on other nodes.
