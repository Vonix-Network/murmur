<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Owner-requested installation

1. Inspect `command -v codex`, the existing client's `--version`/help, and nonsecret config metadata before installing; preserve unrelated binaries, aliases and user configuration.
2. When installation is authorized, resolve the official package with `terminal(command="npm view @openai/codex@latest version dist.integrity dist.tarball repository.url --json --registry=https://registry.npmjs.org", timeout=60)`. Pin the returned version/integrity rather than using a mutable latest tag for the installation.
3. Install into the approved user-owned prefix with `terminal(command="npm install --prefix <approved-prefix> --ignore-scripts --no-audit --no-fund --save-exact @openai/codex@<pinned-version> --registry=https://registry.npmjs.org", timeout=180)`, using authorized detached execution if it must outlive the turn. Check package-lock integrity and execute the installed CLI's absolute `--version` path; package download alone is not installation proof.
4. Keep custom-provider setup nonsecret and scoped. Preserve existing default configuration; use an explicit dedicated config home when the packet requires isolation. Use approved credential references, not plaintext key copies. Verify help and run the tool/transport preflight below before dispatch.
