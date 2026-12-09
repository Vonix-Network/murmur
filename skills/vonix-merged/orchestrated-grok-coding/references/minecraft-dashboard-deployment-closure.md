# Static Minecraft dashboard deployment closure

Use this reference when a Minecraft-area dashboard UI is ready for deployment but the backend monitor, telemetry, or automated control plane is still incomplete.

## Scope split

- Keep the UI candidate and backend-monitor candidate as separate candidate identities, pins, acceptance records, and effect records.
- Deploying a static dashboard does **not** activate polling, Pterodactyl control, announcements, player kicks, save/stop/start actions, database writes, or Minecraft server effects.
- The UI must truthfully show unavailable telemetry/control and keep live actions disabled until the backend contract is implemented and separately accepted.
- A pending backend task remains pending; do not revive an incomplete worker draft or treat UI acceptance as backend acceptance.

## Candidate and acceptance closure

1. Pin the exact source commit, tree, pin digest, changed paths, base, and forbidden effects.
2. Build the exact candidate in an isolated staging directory. Run the candidate build, lint/type/static checks, diff/secret/scope checks, and read back the generated artifact identity.
3. Obtain one independent read-only review against the exact pinned candidate. Record browser/runtime gates that were not run instead of inferring them from static evidence.
4. Record Hermes acceptance as pre-effect acceptance. Acceptance authorizes no deployment by itself.

## Reversible static effect

When the owner separately authorizes the static deployment:

1. Capture the current production static root's index hash, file manifest hash, ownership, permissions, and rollback location.
2. Copy the current root to a rollback backup and verify the backup hash/manifest before changing the live root.
3. Prefer a same-filesystem atomic directory exchange when the host supports it (for example, `mv -T --exchange --no-copy`); otherwise use the repository's approved reversible publish procedure. Never assume a swap command is supported without checking it first.
4. Preserve the old root as a second rollback handle until post-deployment verification completes.
5. Restore the intended owner and directory permissions after the exchange, then record the active root and the exact deployed index/asset hashes.

## Post-effect verification

Run independent read-back checks after the swap:

- nginx configuration syntax passes, with existing warnings recorded;
- the application/static-serving service and nginx remain active;
- the named public route returns HTTP 200 with the expected content type and security headers;
- `index.html` references the expected hashed candidate asset;
- the edge-served asset's SHA-256 and byte count match the active file;
- candidate-specific markers (route, title, safety/unavailable text, and required policy wording) are present in the served JavaScript or HTML;
- browser visual/interaction verification is reported separately. If no supported browser/display exists, record it as an explicit residual, never as a pass.

HTTP 200, an active process, a matching asset hash, or a build pass proves only the corresponding layer. None alone proves full browser user-path health.

## Required report fields

Report the candidate identity, changed paths, parent gates, independent verifier and sandbox, Hermes acceptance record, active root, rollback copy, pre/post hashes, public-route result, browser residuals, enabled/disabled backend state, and exact effects performed. Preserve evidence paths. Use `NOT_PERFORMED` for all backend/Minecraft effects that did not occur.

## Session evidence that motivated this reference

- UI candidate: `minecraft-ram-protection-793494c`, commit `793494c0a550d0469186e8f183a3b4caec604e2c`, tree `3d10bca8745e94734df6e036ba761d923e8a257a`.
- Changed paths: `admin-mui/src/pages/MinecraftRamProtection.tsx`, `admin-mui/src/App.tsx`, `admin-mui/src/nav.ts`.
- Effect record: `/root/.hermes/work/coordination/venary/discord-applications/candidates/minecraft-ram-protection-793494c/DEPLOYMENT-RECORD.json`.
- Rollback backup: `/var/backups/venary/admin-mui/dist-pre-minecraft-ram-protection-20260829T054103Z`.
- The deployed Minecraft route returned HTTP 200 and the edge asset hash matched the active asset; browser visual verification remained unavailable because no display/browser session was available.
- The backend monitor remained unimplemented and disabled; no RAM-triggered restart or Minecraft server effect occurred.
