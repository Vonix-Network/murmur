# Migrating users, auth semantics, and SQLite stores

Depth for the acceptance step of a user-data migration. The goal is that every
migrated person signs in on day one with the password they already have, and that
the migrated rows are provably the ones being served.

## 1. Read the upstream auth implementation first

Before writing an importer, find how the OLD app resolved an account. The
resolution predicate is part of the contract you are migrating.

```bash
grep -rn "SELECT.*FROM users" <old-app>/server/modules/auth/ | head
```

A legacy login commonly reads:

```sql
SELECT * FROM users
WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)
```

That means users sign in with **either** identifier. If the new handler matches
`username` only, every user who types their email gets `invalid_credentials`
while their password is perfectly valid. The symptom is indistinguishable from a
broken hash and sends you hunting in the wrong layer.

Reproduce it exactly, case-insensitivity included:

```sql
SELECT id, username, email, password, display_name, banned, ban_reason, imported, role
FROM accounts
WHERE username = ?1 OR lower(email) = ?1
LIMIT 1
```

## 2. Derive the username validator from the live rows

Do not invent a charset. Query what is actually stored:

```bash
psql -d <db> -At -c \
  "SELECT username FROM users WHERE username !~ '^[a-zA-Z0-9_-]+$' LIMIT 20"
```

Real datasets contain spaces, trailing periods, and full email addresses used as
usernames. An alnum-only rule silently drops them.

Sound validator shape:

- reject control characters (`c.is_control()`);
- bound length (generous ceiling — email-as-username needs more than 24);
- allow everything else.

Usernames are not a security boundary. The password, the session cookie, and CSRF
are. Tightening a charset buys nothing and costs you real accounts.

Align the importer's validator to the app's validator. Two implementations with
different rules will disagree: the importer reports rows as importable while the
login path rejects them, or the reverse. Change both together, and update the
unit test that asserts the old strict behaviour.

## 3. Carry `role` through login

A login function that constructs the account object with a hardcoded default:

```rust
Ok(Account { id, username, email, display_name,
             role: "user".into(),   // BUG: column never selected
             imported: imported != 0 })
```

authenticates every admin successfully and then denies them the panel. It looks
like a permissions bug, not an auth bug. Select the column and assert it:

```rust
assert_eq!(a.login("boss", "adminpassword").unwrap().role, "admin");
```

## 4. Preserve defective-but-real identifiers

A legacy email missing its dot (`user@gmailcom`) is a typo in the source data, not
a reason to drop the account. Import it, count it, and report the count so it can
be corrected later. Dropping a user for a malformed email locks them out
permanently with no visible reason.

## 5. Prove the import is idempotent

Run the import twice; account count must be identical and no duplicates created.
The second run is the evidence, not the first.

## 6. Test with a credential you control

A `401` proves only that lookup-or-verify failed somewhere. Posting a knowingly
wrong password to "confirm" a login bug proves nothing — it returns `401` whether
the code is correct or broken.

Register (or plant) a throwaway account with a known password, then exercise
every path:

| Case | Expect |
|---|---|
| username + correct password | 200, session cookie set |
| email + correct password | 200 |
| UPPERCASE EMAIL + correct password | 200 |
| email + wrong password | 401 |
| unknown user | 401, identical body to wrong-password |
| migrated admin | role preserved |

Remove the throwaway account afterwards and confirm the count returns to the
migrated total.

Verify the bcrypt variant end-to-end too: a `$2a$` hash from the legacy JS stack
must still verify after import, so compare the stored string byte-for-byte with
the source row. Do not "normalize" a hash that already verifies — and do not
conclude a hash is broken without a test vector you generated yourself.

## 7. Copying a SQLite store into a live service

A running SQLite service overwrites a database file copied underneath it: the
process holds the file open and its WAL checkpoint rewrites the inode. The result
is **the same file size and a different hash**, which reads as "the migration did
nothing" rather than as a copy failure.

```bash
systemctl stop <unit>
rm -f  <dir>/db.sqlite-shm <dir>/db.sqlite-wal
scp    new.sqlite <host>:<dir>/db.sqlite
sha256sum new.sqlite
ssh <host> sha256sum <dir>/db.sqlite      # must match
systemctl start <unit>
# after start, hash again: divergence means the service recreated the file
```

Confirm which file the process actually holds open before blaming the copy:

```bash
ls -l /proc/$(systemctl show <unit> -p MainPID --value)/fd | grep '\.db'
```

A wrong working directory or a fresh-schema-on-boot path recreates an empty DB
that silently serves the old tier's data loss.

## 8. Prove completeness with a keyed diff, not a count match

Equal row counts are not evidence that the right rows arrived. The owner asks
"did you migrate everyone?" precisely because a count is the weakest possible
answer, and a count can match while identities differ.

Build two sorted key lists and diff them by **key**, not by line:

```bash
ssh <src-host> "psql -d <db> -At -c 'SELECT lower(username) FROM users ORDER BY 1'" > /tmp/up.txt
ssh <dst-host> "sqlite3 <db> 'SELECT username FROM accounts ORDER BY 1'"        > /tmp/new.txt

sort /tmp/up.txt | uniq -d                          # upstream collisions
comm -23 <(sort -u /tmp/up.txt) <(sort -u /tmp/new.txt)   # missing
comm -13 <(sort -u /tmp/up.txt) <(sort -u /tmp/new.txt)   # extra
```

Then compare the payloads that matter, keyed by username in a script rather than
with `diff` on delimited lines:

```python
up  = dict(line.rstrip().split('|')[:1] + [tuple(line.rstrip().split('|')[1:3])] for line in open('/tmp/up_rows'))
new = ...  # same shape
assert not [k for k in up if k not in new]              # missing
assert not [k for k in new if k not in up]              # extra
assert not [k for k in up if up[k][0] != new[k][0]]     # password hashes
assert not [k for k in up if up[k][1] != new[k][1]]     # roles
```

Three traps that produce **false mismatches** here:

- **`diff` on delimited lines is not a comparison.** `|` sorts differently from
  how the shell collates, so identical rows appear as delete+add pairs. Key the
  records first, then compare field by field.
- **Normalising case upstream can collapse rows.** If you lowercase usernames on
  import, `uniq -d` on the lowercased source list tells you whether two distinct
  accounts now share one key — a real data-loss path to report, not to silently
  merge.
- **Count the store the APP actually reads.** A `users` table being complete says
  nothing if a second table (`members`, `identities`, `linked_accounts`) is what
  the feature queries. Check every candidate store, then say which one you proved.

Report the result as counts *and* the diff, including per-role tallies on both
sides. That is what closes a "did you migrate everyone" challenge.

## 9. Bulk-exporting rows over ssh

Nested shell quoting destroys a tab separator. `psql -F "\t"` collapses through
the layers, rows stop splitting into columns, and the import inserts **0 rows and
exits 0** — which reads as an empty source.

Use a delimiter that survives (`-F '|'`) and make the exporter refuse silence:

- print the parsed field list of the first fetched row (a splitting failure is
  then immediately visible);
- count and print rows skipped for unknown key and for bad timestamp;
- `raise SystemExit` when `inserted == 0`.

Also print the per-group counts after insert (`GROUP BY <key>`) so a partial load
is obvious against the source inventory.
