<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Route coverage that matches the incumbent

To answer "does the new console cover the old one", enumerate both sides rather than
recalling:

```bash
# old surface (bundled JS)
grep -rhoE "router\.(get|post|put|patch|delete)\(['\"][^'\"]*" <old>/modules/*/*.js | sort -u
# new surface
grep -oE '"/api/admin/[^"]*"' crates/api/src/main.rs | sort -u
```

Group by first path segment and report read/write counts per area. Naming the
uncovered areas explicitly is the deliverable; "parity" without that list is a
claim the owner will falsify with one click.

# Theming the console, and importing third-party UI under a strict CSP

Depth for two adjacent jobs on the Vonix console: giving it a new design system,
and bringing in an owner-supplied HTML component without weakening the security
policy. SKILL.md carries the always-on rules; this file carries the mechanics.
