# Fixing the diagnosis (forking the mod)

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

When the diagnosis points to a specific mod that's abandoned upstream:
- **Load the `forge-mod-maintenance-fork` skill** for the fork → patch → build → release workflow.
- The two skills compose: this skill handles the *diagnosis* and the *deployment window*; the fork skill handles the *fix and ship*.
- Don't deploy the fork yet — finish here with the release URL, hand to the user for the maintenance window. The player-safety / kick-for-restart sequence in this skill is what governs going live.
