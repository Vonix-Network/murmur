# Canonical Vonix project boundaries

Use this gate before any Vonix source edit, candidate, GitHub snapshot, deployment, or rollback.

## Separate projects

- Home website: `/var/www/VonixNetworkHome-v13-work` ↔ `Vonix-Network/vonix-network-home`
- Venary backend/admin: `/var/www/VenaryService` ↔ `Vonix-Network/Venary`
- Social: separate project; resolve its live source from its own vhost/service and do not merge it into Home or Venary.

## Invariants

1. Each project has one canonical authoring folder and one GitHub repository/lineage. Do not edit sibling clones, historical trees, old worktrees, or deployment staging as source.
2. Create a GitHub rollback checkpoint before each material phase. Never force-push or rewrite shared history; read back the remote branch and commit SHA after a push.
3. Source, candidate, generated artifact, deployed root, runtime service, and public user path are separate identities. Resolve each from live config and verify each independently.
4. Home work must not modify Venary or Social; Venary work must not modify Home or Social. A shared API/domain does not make the projects one repository.
5. Runtime data, backups, uploads, generated output, agent state, credentials, and protected payloads stay out of commits, prompts, logs, and reports. Credential values are `[REDACTED]`.
6. If a path or lineage is ambiguous, stop and inventory it before moving, deleting, committing, pushing, or deploying.

## Completion evidence

Record the exact canonical path, remote URL, branch/commit, changed paths, secret/generated exclusions, deterministic gates, and rollback checkpoint. A worker claim, source presence, service-active state, or successful push alone is not acceptance or deployment proof.
