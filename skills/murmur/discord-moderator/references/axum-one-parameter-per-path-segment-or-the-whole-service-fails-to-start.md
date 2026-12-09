<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Axum: one parameter per path segment, or the whole service fails to start

`/themes/{id}.css` is an **invalid** axum route. The panic happens at router
construction, so the process exits during boot and every request returns 502 — not a
404 for the bad path, the entire service.

- Keep one parameter per segment: `/themes/{id}`, then strip the extension in the
  handler (`id.strip_suffix(".css")`).
- Register a path **once** with both methods on it
  (`get(h).post(h2)`); repeated `.route()` calls on the same literal shadow or are
  rejected, and the symptom is one method mysteriously missing.
- A new route is a startup risk, so verify with `systemctl is-active` **and**
  `journalctl -u <unit> | grep -i panic` after deploy. `activating` on a young unit
  is a crash loop, not a slow start.
- When a helper is typed `&'static str` and you need to pass a runtime-built value,
  relax it to `impl AsRef<str>` rather than leaking the string.

# Discord Applications — Question Coverage and Live Read-back

Use this reference for any Venary `/apply` staff-application catalog or DM-questionnaire change.
