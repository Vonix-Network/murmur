# Restoring SOUL.md from an older Hermes profile

Use when the owner says to restore, rebuild, or "fix SOUL to root" after a server
migration or profile import, or when the live `SOUL.md` is the untouched stock file and
an older profile carries the real operating contract.

## Locate the source before writing anything

An imported old-server tree usually holds several candidate SOUL files. Pick by SCOPE,
not by size:

- `<import>/root-SOUL.md` — the root/default profile constitution. This is the right
  source when the owner says "SOUL to root".
- `<import>/profiles-all/<name>/SOUL.md` — per-agent role contracts (a domain manager, a
  Minecraft operator, a web specialist). Adopting one of these makes the default profile
  a narrowed specialist; do not use it for the root profile.

```bash
find <import_root> -iname 'SOUL*.md' -not -path '*/node_modules/*'
wc -c <import_root>/root-SOUL.md <import_root>/profiles-all/*/SOUL.md
```

Confirm the live file is actually stock before treating this as a restore. If
`~/.hermes/SOUL.md` is identical to (or a short append onto) the bundled
`~/.hermes/hermes-agent/SOUL.md`, it is the seeded default and nothing was customised:

```bash
diff "$HOME/.hermes/hermes-agent/SOUL.md" "$HOME/.hermes/SOUL.md"
```

## Set the boundary before editing

A SOUL rewrite is a material doctrine change. The owner's request to fix SOUL is write
authority for `SOUL.md` only — it is NOT authority to also rewrite `MEMORY.md`, `USER.md`,
skills, or routing config in the same pass. Stage any adjacent cleanup separately.

For explicit owner authorization to restore a specific known-good source, apply directly
and keep a backup as the rollback path. For a *proposed* or newly-composed doctrine text
that the owner has not seen, freeze it as a candidate and get review first.

## Adapt, do not transcribe

An old-server SOUL routinely references infrastructure that does not exist on the target
host. Transcribing it verbatim writes standing orders to read missing files and to
delegate to profiles that are not installed. For every path, profile, and service name in
the source, verify it exists on THIS host and either keep, adapt, or drop it. Record which
items you dropped and why, and surface that list to the owner — a silently dropped
doctrine block is the dangerous outcome, an explicitly reported one is a decision.

Check at minimum:

- absolute paths named as records to reopen (coordination dirs, registries, ledgers);
- every profile identity the text delegates to, against the live profile list;
- the agent identity string, against the name this deployment actually answers to.

```bash
# do the referenced records actually exist here?
ls -d <referenced_record_dir> 2>&1 | head
# single-profile or multi-profile host?
ls -d "$HOME/.hermes/profiles"/* 2>/dev/null | head
```

A host with no `profiles/` directory is single-profile; an orchestrator block that
fans work across named profiles is inert there.

## Prefer the live tool inventory over the old text

Where the source describes external tools or approval mechanics, keep the DOCTRINE and
take the MECHANISM from current reality. Re-verify any model or provider identifier the
text names before it becomes standing policy, and leave the identifier in the routing
configuration rather than in SOUL.

## Apply and verify

1. Back up the live file with a dated suffix; never overwrite without one.
2. Write the adapted text, then re-read and hash it; require the on-disk hash to match the
   reviewed candidate exactly.
3. Confirm the always-loaded prompt actually grew by roughly the delta — this proves the
   file is being picked up rather than merely saved:

```bash
hermes prompt-size --platform <platform> --json > /tmp/ps.json
# compare system_prompt.chars against the pre-change value
```

4. Grep for the doctrine section headings the owner expects, to prove each survived.
5. Scan the result for credential-shaped tokens and require zero matches.
6. Keep the backup path and the candidate hash in the report.

## Removing a doctrine concept: count its consumers first

When the owner asks to DELETE a doctrine concept from SOUL rather than add one (for
example retiring a risk-tier scale or an ownership framing), do not apply the edit and
stop. SOUL is the definition site; skills cite it by name. Deleting the definition leaves
every citing skill pointing at a term that no longer exists, and a weaker model reading
that term has nothing to resolve it against.

Before applying, grep the whole library for the concept's identifiers and report the
count as part of the change, with options:

```bash
# how many skills reference the concept (scale names, tier labels, framing phrases)?
grep -rlE '\bR[0-4]\b|<concept-token>' "$SKILLS_ROOT" --include=SKILL.md \
  | grep -v '/\.archive/' | wc -l
```

Then let the owner choose the blast radius explicitly — root-only delete with the citing
skills fixed later, root delete plus a scoped rewrite pass, or root delete with the
citations reworded by the curator. Do NOT quietly widen the edit to the citing skills; a
SOUL request is authority for SOUL alone. Report the count even when the owner does not
ask, because an undefined term propagating into the loaded skills is a silent defect.

## Done when

- The source was chosen by scope and its stock-vs-custom state was verified.
- Every host-specific reference in the text is verified, adapted, or dropped-and-reported.
- Live hash matches the reviewed candidate; prompt bytes rose accordingly.
- Expected doctrine sections are present; credential scan is clean.
- The backup path is recorded and no adjacent store was mutated.
- For a concept REMOVAL, the count of citing skills is reported and the owner chose the
  blast radius before the delete was applied.
