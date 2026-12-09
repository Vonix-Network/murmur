# Private-repository update → Discord target post

Use this reference when a human-facing Discord update must be derived from a private GitHub repository.

## Gate sequence

1. **Pin source:** record repository, branch/commit, clean-tree state, and relevant docs/history. Do not include credential values in the packet.
2. **Classify the effect:** private-source inspection plus one external Discord write is at least R3. A user request can supply effect authority for the explicitly named channel, but acceptance and effect authority remain separate.
3. **Draft under 2,000 characters:** plain text is usually the right surface for a readable update. Shorten rather than send multiple messages unless the user asked for a thread or multipart post.
4. **Keep evidence classes separate:**
   - local compile/build result;
   - automated CI result, including post-build guard failures;
   - runtime/production/deployment state;
   - compatibility-contract documentation versus executed compatibility tests.
5. **Independent verification:** use a separate read-only execution to check claims against README/changelog/source, detect stale documentation, inspect the final character count, scan for credential-like strings, verify target resolution, and confirm no deployment overclaim.
6. **Send once via REST:** POST `/api/v10/channels/<channel_id>/messages` with `content` and `allowed_mentions: {"parse": []}`. Keep the token confined to the delivery subprocess.
7. **Read back:** GET the returned message ID. Require HTTP 200, matching `id` and `channel_id`, exact content equality, and the expected `embeds` count. For a plain update, expect zero embeds.

## Useful evidence language

Prefer:

- “Local build passed; the test task reported no test sources.”
- “CI compilation passed, but the workflow’s verification guard failed.”
- “The repository documents a compatibility contract; runtime compatibility tests are not claimed as executed.”
- “No deployment or production-health claim is being made.”

Avoid collapsing these into “fully verified,” “production-ready,” “deployed,” or “compatibility confirmed.”

## Common failure caught by review

A message can be factually detailed yet still fail delivery because it exceeds Discord’s 2,000-character content limit. Check the final serialized content, not an earlier draft. A successful POST is not enough: read back the exact message and verify the channel and content.
