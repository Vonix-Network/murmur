<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 4: land changes as pinned, dry-run-verified SQL

Never connect the builder to production. Emit numbered `.sql` files, then prove each one
inside a **rolled-back transaction** and show pre/post counts:

```bash
# strip BEGIN/COMMIT, run inside an explicit txn, read back, ROLLBACK
sudo -u postgres psql -q -d DB -f - <<'SQL'
BEGIN;
\i /tmp/stage/01_x.sql
select 'post: '||count(*) from t where <new condition>;
ROLLBACK;
select 'after rollback: '||count(*) from t where <new condition>;   -- must be 0
SQL
```

Always `pg_dump` the affected tables **and** `tar` the wiki tree to a timestamped backup dir
before applying. Report the rollback path in the final message.

**Pitfalls found the hard way:**

- `sudo -u postgres psql -f /root/...` fails with *Permission denied*: the postgres user
  cannot traverse `/root` (0700). **This is not one path — it is every path that crosses the
  root→postgres boundary**, and each one fails separately: the `pg_dump` output file, the
  generated `.sql` input file, and the backup directory all need a world-readable staging
  location. Stage under `/tmp` with `chmod 0777` for directories / `0644` for files, then move
  the artifacts into `/root` for retention afterwards. A deploy that fixes only the input path
  will fail on the output path one step later.
- Multi-line SQL over `ssh` breaks on quoting. Pipe a heredoc to `psql -f -`; never build
  nested quotes. Write files locally and `scp` them rather than embedding Python in shell.
- A table column named `id` needs `nextval(...)`; check `column_default` before inserting.
- `ON CONFLICT (a,b)` needs a real unique index — verify with `pg_indexes` first.
- Upserts that change a row count are only idempotent if you **delete your own rows first**
  (mark ownership with a path prefix, e.g. `recipe_file LIKE 'pack_slug/%'`).
- Windows-authored markdown is CRLF; force `newline="\n"` so bodies match the Unix tree.
