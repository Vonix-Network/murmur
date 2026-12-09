# Profile prompt exposure and config simulation

Use this reference when a profile appears to have skills on disk but does not reliably use them, or when measuring a proposed config/toolset cost change.

## Runtime exposure audit

1. Run `hermes skills list` only as a file/catalog inventory.
2. Run `hermes -p <profile> prompt-size --platform <platform> --json` for the exact runtime surface.
3. Inspect `platform_toolsets.<platform>`. If it omits `skills`, a zero-byte skill index can be intentional even while files exist.
4. For every channel binding, resolve each name through that profile's local skills and `skills.external_dirs`; a configured name is not activation proof.
5. Run a fresh loader/session probe and record selected, missing, and unexpectedly loaded skills.

## Private candidate simulation

1. Create a mode-0700 temporary `HERMES_HOME`.
2. Copy the config privately and link only the non-secret profile assets needed for assembly.
3. Apply the proposed delta only inside the temporary home.
4. Compare system-prompt bytes, skill-index bytes, tool-schema bytes/count, and required bound-skill resolution.
5. Emit sanitized metrics only; never copy raw config into a review packet.
6. Delete the temporary home after evidence is written.

## Comment-preserving YAML

In the audited Hermes v0.20.4 build, `hermes config set` removed YAML comments. Treat this as version-scoped behavior and recheck after Hermes updates. When comments must survive, use a round-trip editor such as `ruamel.yaml`; verify parsed values, file permissions, comment count, unrelated-key preservation, and baseline hashes before promotion.

## Evidence boundary

Static prompt/tool byte deltas prove assembly size only. They do not prove provider billing, cache reuse, latency, or quality. A file, config entry, service process, or channel binding is not activation evidence without the exact runtime probe.
