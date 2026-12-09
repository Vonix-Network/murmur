<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Stop conditions

Stop before mutation or publish when:

- the authoritative roster cannot be identified;
- the target panel/menu is ambiguous;
- any server's role snowflake is guessed, stale, or not proven against the configured guild;
- a missing Discord role would need to be created without separate owner authority;
- the candidate exceeds Discord component caps or cannot preserve existing entries;
- independent verification or downstream message read-back is unavailable.

Do not claim "all servers are covered" from database labels alone. Report ticket-panel parity, role-menu parity, and Discord visibility as separate states.

# Rust port type fidelity (tokio-postgres against the Venary schema)

Depth for the SKILL.md rule: tokio-postgres decodes by EXACT SQL type, so a
wrong Rust target is a runtime panic, not a coercion. In a long-lived service
that panic is a process death.
