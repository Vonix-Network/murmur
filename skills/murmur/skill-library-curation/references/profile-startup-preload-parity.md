# Profile Startup Preload Parity

Use when a separate Hermes profile must receive the same startup training/load shape as an established profile.

## Safe pattern

1. Select a compact, ordered class-level router bundle. Preload routers only; keep deep references, panel runbooks, full KB bodies, and incident/developer specialists lazy.
2. Bind the bundle at the profile's supported channel/session-start surface (`channel_skill_bindings` for Discord/Slack where available). Do not rely on prose in SOUL or memory alone.
3. If the profile has a local copy of a skill, do not expose a broad external root containing another copy of the same name. Narrow `skills.external_dirs` to disjoint category roots or otherwise ensure the local copy wins without a collision.
4. Cross-profile edits require explicit owner direction and must remain tenant-agnostic. Never copy credentials, player data, tenant IDs, server IPs, raw logs, or private paths.

## Verification ladder

- Parse the target profile YAML and assert the exact ordered bundle.
- Resolve the channel binding with the live gateway resolver.
- Scan the effective catalog and assert each bound name resolves exactly once.
- Run the actual preload builder and require all names loaded with no missing identifiers.
- Inspect the constructed prompt size as a proxy, not billed-token proof.
- A written config is not activation evidence until the next fresh gateway/session reads it; do not claim restart or activation unless separately exercised.

## Pitfalls

- Binding only the shared-learning router and forgetting the domain router.
- Preloading every specialist “for training parity,” causing prompt/cache bloat.
- Adding a broad external skills root that creates duplicate-name collisions.
- Treating SOUL/MEMORY wording or a config diff as runtime activation.
