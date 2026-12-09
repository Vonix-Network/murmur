# FTB modpack deployment (Architect's Exodus, Skies, Inferno, Stone Block, etc.)

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

For full-pack provisioning or version-updates of FTB-Team modpacks, **load `references/ftb-modpack-deployment.md`**. It covers the complete recipe: CurseForge URL → bootstrap → FTB Server Installer (non-interactive flags) → Vonix 4-mod injection (LP + VSU + Viscord + VG) → pre-injection sqlite-collision audit → parity boot → tarball build → SFTP upload (mandatory for >1GB, signed-URL is capped) → server-side decompress → `unix_args.txt` placement fix → start. Also covers the recurring pack-update workflow (FTB version bumps).

The trigger conditions: user names an FTB pack ("install FTB Architect's Exodus on <sid>"), drops an `https://www.curseforge.com/minecraft/modpacks/ftb-...` URL, or says "update the FTB pack on <server>." Load that reference + `references/vsu-sqlite-jpms-collision.md` (the canonical pre-deploy crash class) and follow the Step 1-8 procedure.
