<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Safe probe shape

Use the service's `Config.getDatabaseConfig()` and an in-process `pg` pool. Emit only booleans, slugs, counts, and question sort positions; never emit connection strings, credentials, applicant answers, or raw submission payloads.

```sql
SELECT a.slug, a.name, q.sort_order, q.prompt
FROM discord_applications a
LEFT JOIN discord_application_questions q
  ON q.application_id = a.id
WHERE a.enabled = 1
ORDER BY a.slug, q.sort_order;
```

Classify prompts with explicit, reviewable checks for timezone, availability/coverage, and languages/speaking/proficiency. Keep the exact prompt text out of routine logs unless it is public configuration and needed for a bounded review.
