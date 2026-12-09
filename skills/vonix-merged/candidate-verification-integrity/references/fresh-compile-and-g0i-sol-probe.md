# Fresh compile evidence and G0I Sol no-op probe

Use after a worker or manager reports Gradle success, or when Sol is routed through G0I because Routera GPT is down. Does not authorize acceptance or effects.

## UP-TO-DATE is not independent compile proof

A Gradle `BUILD SUCCESSFUL` whose actionable tasks are only `UP-TO-DATE` is **not** independent compile evidence. Sol may `BLOCKED` on that gap even when source review and jar hashes pass.

Required fresh-compile evidence for a successor pin:

- command includes `clean` and `--rerun-tasks`
- log shows executed `compileJava` / `remapJar` (not only `UP-TO-DATE`)
- example pass line: `15 actionable tasks: 15 executed`
- parent independently hashes the new jars (hashes usually change vs the UP-TO-DATE artifacts)

Parent-owned UP-TO-DATE reruns cannot be promoted to independent compile proof.

## G0I Sol must prove it acted

G0I Sol is known to claim success without acting. Before a long review:

1. Write a marker file with a parent-known SHA-256.
2. Require Sol to run `sha256sum` on that file via a tool.
3. Parent-compare the returned digest. Mismatch or missing tool call = no route proof.

After a real review:

- require a durable verdict file with `VERDICT`, pin id, `TOOLS_USED`, and cited file:line evidence
- parent spot-checks those lines against the live pin
- a verdict that names hashes/lines that do not exist is no verdict

Owner-authorized G0I identity is `gpt-5.6-sol` via `g0i_codex`. `openai/gpt-5.6-sol` 404s on `https://api.g0i.ai/v1/responses`. G0I is logged → non-sensitive only.

Codex/Claude CLI mapping from Hermes providers: `hermes-model-routing` → `references/codex-claude-cli-hermes-provider-mapping.md`.
