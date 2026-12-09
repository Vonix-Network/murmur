# /opt/veltsupport seed-SQL pitfalls (2026-07-08)

`build_seed_sql.py` emits inserts without trailing semicolons, and string-concatenation can detach the terminator onto a stray line. That produces `psql: syntax error at or near "INSERT"`.


## Fix sequence

1. Remove `BEGIN/COMMIT` wrapper if present.
2. Replace dangling `true)` after `site_pages` rows back to `true);`.
3. Use regex to insert `;` before `\n\nINSERT INTO` blocks.
4. Re-add `BEGIN;` / `COMMIT;`.
5. If `ON CONFLICT ... DO NOTHING` is present, verify the target table has the matching unique constraint; otherwise drop the clause.


## Schema mismatch: `needs_research`

`build_seed_sql.py` emits a `needs_research` column that does not exist on `velt_faq_entries`. Replace it with `tags`, and encode placeholders as `ARRAY['needs_research']::text[]` so operators can query them with `'needs_research' = ANY(tags)`.


## Idempotent re-import

Prefer `ON CONFLICT DO NOTHING`. If the constraint shape is wrong, remove the clause.
