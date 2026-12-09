# Sharing and safety decision tree

Source: `docs/developer/sharing-and-safety.md` in `agent0ai/agent-zero`.

## Choose the publication path

| Work type | Correct home |
| --- | --- |
| Core bugfix, core test, built-in documentation | Clean fork/clone of `agent0ai/agent-zero`, then upstream PR |
| Standalone community plugin | Dedicated public plugin repository; submit current index entry to `agent0ai/a0-plugins` |
| Reusable procedural knowledge | `usr/skills/` during development, then `skills/` or a dedicated public collection |
| Credentials, customer data, local experiments, machine-specific assets | Private workspace, private repository, `usr/`, or outside public contribution paths |

## Core contribution path

1. Fork the main repository publicly when the branch may become a PR head.
2. Add an `upstream` remote and sync from the current upstream target branch.
3. Create one focused branch.
4. Keep the branch alive until the PR is merged or intentionally closed.
5. Open the PR across forks and record exact tests.

The active target branch comes from current upstream practice or maintainer guidance. Do not hardcode an assumed branch.

## Public-artifact exclusions

Keep these out of public forks and PRs unless explicitly intended and sanitized:

- credentials, tokens, API keys, `.env` files, customer secrets;
- local-only experiments, snapshots, and branch archaeology;
- customer-specific logic or data;
- machine configuration, caches, virtual environments, and editor debris;
- temporary notes, scratch files, private reports, and unrelated formatting churn.

## Maintainer-edit warning

If a fork branch contains GitHub Actions workflows, GitHub may offer `Allow edits and access to secrets by maintainers`. Enable it only when maintainers editing workflow files on that branch is explicitly acceptable. Do not leave sensitive values or private automation in a branch intended for public sharing.

## Pre-publication gate

Before publishing or opening a PR:

- confirm the change belongs in the selected path;
- remove secrets and local-only artifacts;
- search open and recently closed upstream PRs for overlap;
- verify the diff is narrow and reviewable;
- run and record the relevant tests;
- confirm the source branch is public when it will back an upstream PR;
- retain a private backup of important work.

## Authority boundary

This reference informs packaging and privacy decisions. It does not authorize publication, pushing, PR creation, or disclosure. Those effects require separate owner authority and independent verification of the exact candidate.
