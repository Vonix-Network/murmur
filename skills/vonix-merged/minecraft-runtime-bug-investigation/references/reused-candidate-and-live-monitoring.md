# Reused-candidate and live-monitoring gates

Use this reference when continuing a repaired Minecraft candidate or when an owner asks for monitoring without a restart.

## Candidate continuity

1. If the owner says to reuse the prior candidate tree, inspect that exact source tree and its recorded pin first. Continue it in place with a successor pin; do not silently create an unrelated extraction or implementation tree.
2. Keep the predecessor artifact identity immutable in evidence. Version a material repair as a successor rather than relabeling or overwriting the accepted predecessor.
3. If the predecessor disposable runtime tree was already cleaned, say so plainly. Reuse the existing source tree and, if a new disposable runtime is required, use one isolated extraction only and label the fallback; never misrepresent it as the old staging tree.
4. Enable the exact feature path implicated by the incident. A default-disabled config can produce a false clean boot when the failing mixin or code path is config-gated.
5. Gate the exact packaged artifact: hash the JAR, stage it into the disposable `mods/` directory, verify the runtime log names the intended mod, and require readiness plus absence of the target fatal signature. Process exit alone is not acceptance.

## No-restart monitoring

1. Treat the owner's statement that the server is running as a lead, not direct host access. Inspect local processes and listening ports read-only before designing a script.
2. A Spark share URL is a report/snapshot endpoint. It is useful for profiling evidence but is not proof of a continuous telemetry stream or a live control channel.
3. For direct monitoring, require an approved live route: a configured Pterodactyl/MCP read-only path, a readable remote `latest.log`/`debug.log`, or an explicitly accessible local process/log path. Do not guess hosts, SSH targets, credentials, panel IDs, or remote roots.
4. Never restart, stop, mutate config, issue console commands, or alter the world merely to establish monitoring. A monitoring probe must be bounded, read-only, and separately verified.
5. Report the monitoring boundary explicitly: local process/port inspection, log sampling, Spark snapshot, or live panel telemetry. Do not call one boundary another.
6. For TPS complaints, keep MSPT/TPS, CPU/RAM, garbage collection, chunk-generation warnings, worker contention, player activity, and mod-stack A/B comparisons as separate signals. A stable no-mod baseline means a performance benefit remains unproven; it does not by itself prove causality.

## Stop conditions

Stop and request the smallest missing access detail when no approved direct route exists. Do not substitute a failed or unavailable monitoring attempt with a claim of continuous observation.
