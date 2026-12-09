# Wiring audit — what is miswired, unwired, or still only in the legacy binary

How to produce a trustworthy inventory of a half-migrated service. Written for
Vonix (Rust web app replacing a Node AIO) but the method is general.

## Why not diff the route tables

A first pass that scrapes both sides' route registrations and diffs the strings
reports almost everything as "missing" and is not credible. Two reasons:

1. **Paths are module-relative in Express.** `router.get('/servers')` inside
   `modules/minecraft/` is really `GET /api/minecraft/servers`. Diffing the raw
   strings is meaningless until the mount prefix from `app.use(...)` is applied.
2. **The Rust side groups differently.** One handler may serve several legacy
   paths; matching by exact string misses the surface that already exists.

Use the path diff only to **generate leads**, then confirm every lead by
behaviour. A number like "402 routes unported" is a rumour, not a finding.

## The four buckets

Every candidate belongs in exactly one:

| bucket | meaning | how to confirm |
|---|---|---|
| **broken** | exists on both, the new one misbehaves | hit it and read the response |
| **unwired** | code exists in the new app, nothing routes to it | grep for the handler, then probe the path |
| **mirrored** | data/behaviour present under a *different* shape or path | load the equivalent page/endpoint and compare payloads |
| **binary-only** | reference serves it, new app has nothing | 404 on the new edge, 200 on the reference |

"Mirrored" is the bucket people miss. A capability that is fully ported under a
new name is not a gap; reporting it as one wastes the reader's trust.

## Probe three ways, not one

For each surface, query all three and compare:

```bash
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:<reference-port>/api/x   # legacy backend
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:<new-port>/api/x         # new app
curl -s -o /dev/null -w "%{http_code}" https://<public-host>/api/x               # public edge
```

- reference 200 + new 404 + public 404 → **binary-only** (true gap)
- reference 200 + new 404 + public **200 on a different hostname** → **not a gap**:
  it moved host, which is a routing decision, not missing code
- both 200 → compare the payload shape; contracted fields may still be dropped
- 401/403 on both → the route exists and is gated; not missing

**A 200 on the legacy host is the single most important check.** Without it you
will report "never ported" for things that are simply served from another vhost,
and every recommendation built on that will be wrong.

## Field-level gaps hide behind a working endpoint

An endpoint can answer 200 on both sides and still be missing half its contract.
Diff the **keys**, not just the status:

```bash
curl -s <old> | python3 -c "import sys,json;print(sorted(json.load(sys.stdin)[0]))"
curl -s <new> | python3 -c "import sys,json;print(sorted(json.load(sys.stdin)[0]))"
```

Fields that are silently dropped are real findings — especially provenance fields
(`image_sources`-style) that a UI needs and that no error message will ever
mention. See the config-drop section of SKILL.md for the struct-hop method of
tracing one back to the page.

## Check for two-deployment hazards

Before recommending any migration, establish:

- **Which database the new app actually connects to.** Same table names in two
databases is the default failure here: the app reports success against a database
  the feature does not use. Print the DSN's non-secret shape (`host`, `user`,
  `dbname`) and list the tables *that user* can see.
- **Whether a second console or service still writes the same data.** Two admin
  surfaces over one database is a drift hazard and belongs in the report.
- **Whether a link/identity table is joinable at all.** If the accounts moved but
  their satellites did not, find the bridge column (`upstream_id`-style) and prove
  it matches 1:1 *before* proposing a migration. Print the match count against the
  source row count.

## Reporting shape

Group by bucket, not by module. For each: what it is, which bucket, one line of
evidence (the status codes or counts), and the wiring or porting it needs. Lead
with the player-visible breaks. Keep "confirmed healthy" as its own short section
so the inventory does not read as uniformly broken.

Name the decision the owner must make separately from the work. "Which hostname
owns the API" changes every row under it; it is not a task.
