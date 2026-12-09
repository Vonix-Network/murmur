<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

1. **Nested template literals in slash option descriptions** (2026-07-27) —
   `` description: `…${`…`}…` `` inside command option objects in `automod.js`
   can SyntaxError and put `venary` into a restart loop. Prefer concatenation or
   precomputed strings. Always `node --check` the edited module before restart.
   When rebuilding large automod blocks, assemble backtick chars via Python line
   lists / `chr(96)` rather than nested template hell.
2. **Unicode lookalike channel names** — trap channel uses non-Latin characters;
   name matching fails; use snowflakes.
3. **Token isolation** — never copy Venary `discord.botToken` into Nyx or DaPanel.
4. **Product boundary** — honeypot rows in the live Venary DB prove nothing about
   Discord Panel automod; panel work stays on `discord-panel-dev`.
5. **Config backups** — `data/config.json.bak*` are secret-bearing; no content
   search.
6. **Owner immunity is code + Discord** — API rejects owner bans, but without a
   hard-skip the bot still *attempts* softban and logs `Missing Permissions`
   (seen 2026-07-27 against guild owner). Always skip owner in automod **and**
   `applyAction` before the API call.
7. **Hierarchy is not a code bug** — if staff roles sit above the bot role,
   softban/kick/ban of compromised admins will correctly fail closed. Fix =
   raise `Vonix.Network` bot role above target staff roles, not blanket Admin
   exempt. Document the raise in honeypot hierarchy-blocked logs.
8. **Softban does not stop rejoin** — by design. Compromised high-value accounts
   may need `/honeypot setaction ban` or manual hard ban after the trap fires.
9. **Logger stale-file ownership** — a root-owned current-day `data/logs/error-*.log` or `security-*.log` can prevent the service or a fresh standalone process from starting even when the directory is writable by `venary`. Inspect metadata only; preserve the file in a root-only backup, correct ownership to `venary`, then verify process/service health and Discord module/bot startup logs.
10. **Safe test only** — never test the trap with the guild owner account; use a
    throwaway alt below the bot in hierarchy.
