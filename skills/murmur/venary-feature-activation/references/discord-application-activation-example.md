# Discord application activation evidence example

This is a reusable evidence shape, not a command transcript. Replace values with fresh results and never include credentials, raw applicant answers, or protected payloads.

```json
{
  "activation_id": "<product-feature-time>",
  "source_pin": "<accepted-pin-path>",
  "configuration_digest": "sha256:<config-digest>",
  "database": {
    "backup": "<root-only-dump-path>",
    "backup_sha256": "sha256:<dump-digest>",
    "migration": "<exact-ledger-filename>",
    "seed_committed": true,
    "application_count": 6,
    "question_count": 74,
    "exact_readback": true,
    "submission_count_after_seed": 0
  },
  "runtime": {
    "unit": "venary.service",
    "active": true,
    "fresh_pid": "<pid>",
    "nrestarts": 0,
    "bot_online": true
  },
  "discord": {
    "guild_command_readback_status": 200,
    "apply_present": true,
    "option": {"name": "application_name", "type": 3, "required": true},
    "all_definitions_resolve": true
  },
  "admin_static": {
    "rollback_archive": "<0600-archive-path>",
    "nginx_test": "pass",
    "origin_asset_match": true,
    "public_fingerprinted_asset_match": true,
    "edge_html_transform": true
  },
  "unexercised_user_paths": ["real member DM intake", "authenticated Admin UI interaction"]
}
```

## Interpretation rules

- `application_count` and `question_count` are claims only when exact configuration read-back passes.
- A command-deploy log is not a Discord registry read-back.
- `edge_html_transform=true` is a residual only when the shell references the exact verified fingerprinted assets and public asset bytes match origin.
- Never create a synthetic submission or send a real member a test DM merely to fill the evidence matrix.
