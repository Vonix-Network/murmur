# Sol tool evidence vs visible reasoning

Complements `references/fresh-compile-and-g0i-sol-probe.md`. Does not authorize acceptance.

## Two different claims

- **Acted:** durable verdict + `TOOLS_USED` + parent-verified hashes and cited `file:line` matches.
- **Visible reasoning:** transcript check-plan, mid-run analysis, or Codex reasoning summaries.

G0I/Codex `--ephemeral` often saves no rollout. `reasoning summaries: none` plus a filled ACCEPT file means you can prove inspection, not a reasoning trace. Report that honestly. Do not upgrade a tool-backed ACCEPT into “it reasoned,” and do not downgrade a hash-matching ACCEPT into a no-op.

## Still required

- Marker-hash probe before a long G0I Sol review.
- Parent spot-check of every cited log/source line.
- Gradle `UP-TO-DATE` is not independent compile proof; need `clean --rerun-tasks` with executed `compileJava`.
