# Social platform advisory-to-build handoff

This reference records the reusable pattern learned from a consolefied social-platform advisory and is intentionally separate from the durable class-level procedure.

## Advisory packet contents

Pin:

- public domain and current live proxy/service target;
- canonical source repository, branch, base commit, and dirty-path policy;
- candidate worktree outside the live checkout;
- non-sensitive allowlist and explicit protected-data exclusions;
- current route/feature inventory;
- owner goals, preserved behavior, proposed IA, input devices, viewport targets, motion/audio defaults;
- contract-drift and regression-risk table;
- beta/production/effect boundaries;
- output schema requiring facts, recommendations, blockers, owner decisions, and `EFFECTS=NOT_PERFORMED`.

Do not pass secrets, runtime databases, private user content, upload bytes, ticket attachments, authentication tokens, cookies, or protected logs to an advisory worker.

## Same-lineage continuation record

Persist, outside the source tree:

```text
packet_digest
candidate_workspace
base_commit
worker_session_id
route/model_selector
observed_model_usage
worker_request_id
advisory_report_path
```

A model selector and a model-usage field are separate evidence. If the CLI exposes a provider alias such as `grok-routera-46`, record both the exact selector used and the model/provider usage returned by the CLI. A fixed-marker auth probe proves only route reachability; the substantive advisory must still complete with a durable report.

After the owner reviews the advisory, resume the same worker only after revalidating the exact scope, candidate, risk/data class, route/model, prompt budget, and effect boundaries. A material owner change creates a successor packet/pin rather than silently extending the original advisory.

## Feature and contract audit pattern

For each existing route or capability, record:

```text
SURFACE=<route/feature>
DISPOSITION=KEEP|REDESIGN|REPLACE|DEFER
OBSERVED_CONTRACT=<source-backed behavior>
REGRESSION_RISK=<low|medium|high + reason>
REQUIRED_GATE=<test/probe/interaction check>
```

Typical high-risk drift to check in social applications:

- client feed cursor/filter names versus server before/tab/offset semantics;
- notification mark-read aliases and missing target links;
- post/comment target IDs in reports and deep links;
- guest profile routes backed by authenticated user lookup;
- media composer UI disconnected from the upload route;
- obsolete embedded messenger controllers after a dedicated messenger host exists;
- cross-subdomain auth cookies and `next` redirects;
- forum permission inheritance;
- game iframe/postMessage save protocols;
- service-worker stale caches after UI phases;
- global realtime fan-out of private/friends-only activity;
- user-visible backend/platform branding that conflicts with the product name.

## Consolefied product pattern

Use a hub plus stable districts rather than a feed-only home:

```text
Hub → stream → post detail
    → rooms/forums
    → circles/friends
    → notifications
    → profile
    → games/interactive content
    → settings/safety
    → external canonical messenger
```

Keep old routes as aliases for a defined transition period. The home hub should show a short, truthful preview and a next action; it should not become a chart dashboard or an infinite feed.

The focus graph should be layered:

```text
system overlay → district chrome → collection → card actions → text input
```

Controller/keyboard acceptance must include focus visibility, directional movement, URL/deep-link behavior, browser Back, overlay restoration, deletion focus, and input release when an embedded game owns the controller.

## Beta and cleanup boundary

Before any beta preview or cleanup:

1. Read the current vhost/proxy/service target and public edge.
2. Confirm whether the hostname already serves another product or public surface.
3. Identify current release, rollback release, source tree, runtime data, backups, and logs.
4. Choose feature flag, isolated process, dedicated preview root, or controlled beta dataset.
5. Preserve current and rollback paths.
6. Pin the exact preview target and owner-authorized effect separately from candidate acceptance.

“Old beta,” “old project,” or “clean up storage” is not an executable target. For ambiguous destructive scope, produce an inventory and stop for an exact deletion manifest. Do not delete a current beta, rollback, source, runtime, or backup because a new product direction exists.

## Future candidate gates

Require independent parent-owned evidence for:

- all old/new routes and aliases;
- guest/auth/moderator/blocked states;
- pagination without duplicates or skips;
- post detail, comments, reactions, subscriptions, reports, and notification links;
- keyboard/controller, pointer/touch, mobile, and reduced-motion paths;
- private-data isolation from search, caches, and realtime events;
- upload abuse controls, blocks/mutes, and report target integrity;
- service-worker cache invalidation;
- build/typecheck/test and backend response shapes;
- real candidate-bound screenshots and browser interactions;
- preview/production non-interference and rollback.

Worker prose, process exit, HTTP 200, source presence, or a polished screenshot is not acceptance.
