<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Catalog-question change recipe

Use this for a bounded change to an existing live `/apply` catalog.

### 1. Enumerate the live scope

Query enabled applications and ordered question metadata first. For a family
such as Minecraft-included applications, use the live slug predicate only to
find candidates, then record the exact resulting slug list and IDs in the
candidate. Do not silently include disabled lanes, historical lanes, or a
second application whose name merely contains a matching word.

Also record metadata-only counts before the effect:

```bash
sudo -u postgres psql -d venary_beta -P pager=off -F $'\\t' -At -c "SELECT a.slug,COUNT(s.id),COUNT(ans.id) FROM discord_applications a LEFT JOIN discord_application_submissions s ON s.application_id=a.id LEFT JOIN discord_application_answers ans ON ans.submission_id=s.id WHERE a.enabled=1 AND a.slug IN ('<exact-target>') GROUP BY a.slug ORDER BY a.slug;"
```

Check `status = 'in_progress'` separately. If any session is active, inspect
whether the runtime chooses the next unanswered question dynamically and decide
whether the new question is safe for that session; do not assume a catalog edit
is future-only without checking the state machine.

### 2. Build the candidate

Pin the exact baseline metadata hash, target IDs/slugs, desired prompt, required
flag, insertion position, existing-row standardizations, preservation rules,
forbidden tables/effects, and the expected read-back matrix. For a username
intake request, prefer one short required prompt and the existing generic answer
storage. Do not create a dedicated field merely to duplicate the answer path.

Preserve existing question IDs and relative order. If one target already has a
bare or semantically equivalent prompt, standardize that row in place. For each
missing target, shift its existing rows by one and insert the new prompt at
`sort_order = 0` in the same transaction. Do not append a second copy and plan
to remove it later.

### 3. Protect and apply the effect

Take a restricted custom-format database backup before mutation:

```bash
sudo -u postgres pg_dump --format=custom --no-owner --no-privileges --file=/tmp/<catalog>.dump venary_beta
install -o root -g root -m 600 /tmp/<catalog>.dump /root/work/<catalog>-pre-effect.dump
```

The SQL should begin with `BEGIN` and fail closed when exact target IDs/slugs,
enabled state, existing question identity, counts, or duplicate absence drift.
Shift only the pinned target rows, insert/update only the intended questions, and
write at most a metadata-only audit record. Never reference submission or answer
tables in the mutation.

If the SQL artifact is root-only, invoke it through shell stdin redirection:

```bash
sudo -u postgres psql -d venary_beta -v ON_ERROR_STOP=1 < /root/work/<catalog>/APPLY.sql
```

Do not use `psql -f` against a root-only path under the `postgres` user; the
server process may be unable to read the artifact even though the invoking shell
can.

### 4. Verify independently and read back

Before the effect, run deterministic candidate/pin, baseline, SQL-scope, backup,
and service-state gates. Have one independent read-only verifier inspect the
exact candidate and transaction without executing SQL, accessing credentials,
or reading applicant answers. Record Hermes acceptance separately from owner
effect authority.

After the effect, query fresh metadata and assert all of the following:

- every exact target lane has exactly one required copy at the intended order;
- existing question IDs remain present and their relative order is preserved;
- only the explicitly named equivalent prompt changed wording;
- no non-target application changed;
- the runtime resolver finds every target enabled;
- submission and answer counts equal the pre-effect metadata snapshot, unless
  a separately identified concurrent applicant action explains the delta;
- the metadata-only audit row identifies the candidate and says applicant answers
  were untouched;
- service state remains healthy, with no restart claimed unless one occurred.

Use the actual before snapshot for preservation counts. Never hard-code a count
from an earlier probe or session summary: a concurrent applicant can change the
submission count while the answer count remains stable, and a guessed baseline
can falsely mark a correct effect as failed.

### 5. Historical and review boundaries

New required questions affect future applications and may be selected for an
in-progress session by the dynamic `nextUnansweredQuestion` query. Do not
backfill completed submissions or rewrite historical answers. The existing admin
submission-detail path is sufficient for reviewing a generic username answer;
separate Minecraft account-link or API verification is a different feature and
requires its own candidate and authority.

Keep candidate, verifier, acceptance, effect, backup, and read-back artifacts in
one reusable work directory. Record exact hashes and paths, but never preserve
answer text, connection strings, tokens, or other protected payloads.

# Discord application submission embeds

Use for Venary `/apply` submission notifications that must remain privacy-safe and dashboard-controlled.
