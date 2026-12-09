<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Canonical project lineage gate

Before cloning, configuring, committing, or pushing a Vonix project, resolve its one canonical local folder and one GitHub repository. Home, Venary, and Social remain separate; do not create a cross-project monorepo or push a sibling checkout. Read back the exact remote/ref/commit after any owner-authorized push. Use `vonix-network` reference `skill_view(name='vonix-network', file_path='references/canonical-project-boundaries.md')`.

Treat repository creation as conditional, not as a required ceremony: first probe the exact owner/name through authenticated `gh repo view`, and if it already exists, reconcile its visibility, default branch, permissions, remote lineage, and target ref instead of issuing a second create. A successful push to an existing private repository proves neither repository creation nor visibility by itself; verify both metadata (`gh repo view --json visibility,defaultBranchRef,viewerPermission`) and the exact remote SHA/tree (`git ls-remote --heads origin <ref>` plus local `git rev-parse <commit>^{tree}`).
