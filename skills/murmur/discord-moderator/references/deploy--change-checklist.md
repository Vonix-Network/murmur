<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Deploy / change checklist

1. Backup touched modules under `/root/DEV/backups/venary-<feature>-<date>/`.
2. Edit only owned paths under `server/modules/discord/` (+ softban in moderation).
3. For Rust ports, query the live schema before editing SQL bindings and run the
   focused crate tests before the full locked package gate.
4. Grep every struct literal, including `#[cfg(test)]` fixtures, after adding a
   shared application-state field; compile failures in test-only initializers are
   easy to miss when checking only the production constructor.
5. Run `node --check` each changed file, or `cargo fmt --check`/`cargo test` for Rust.
   If an inherited Rust file is already unformatted, do not keep whole-file
   formatter churn in a scoped fix: restore it and preserve only the behavioral
   diff, then run compile/tests without pretending unrelated formatting is a gate.
6. `systemctl restart venary` → `is-active` + clean journal.
7. In-process command list + channel resolve (names only).
8. Optional smoke: throwaway alt post in trap → softban + log embed.
