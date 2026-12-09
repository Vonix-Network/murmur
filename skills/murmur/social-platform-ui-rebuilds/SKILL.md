---
name: social-platform-ui-rebuilds
description: Use for consolefied social platform rebuilds.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/social-platform-ui-rebuilds sha256:1e1cf2bdf4016306; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Social platform UI rebuilds

Use this class-level skill when a social/community product needs a substantial redesign into a controller-friendly, keyboard-complete, consolefied web application while preserving real social behavior, URLs, safety, and live-data truth.

This skill governs product structure, interaction architecture, implementation sequencing, and preview boundaries. It does not authorize production publication, DNS changes, deletion, migration, deployment, or host promotion.

## Phase 0 — live/source boundary and product freeze

1. Resolve the live public domain, vhost/service target, canonical source repository, branch/commit, and current dirty state before editing.
2. Keep the social project separate from adjacent home, backend/admin, messenger, operations, or Minecraft projects unless an explicit architecture change is approved.
3. Build a route/feature inventory from the current source and live public surface. Include auth, feed, post detail, comments, reactions, friends, notifications, profile, forums, games, donations, search, settings, moderation, uploads, messaging, redirects, and mobile navigation.
4. Identify source-backed facts, recommendations, hypotheses, and unavailable evidence separately.
5. Freeze the preserved behavior, proposed new information architecture, target viewports, input devices, motion/audio defaults, data contracts, beta boundary, and forbidden effects.
6. If implementation follows an advisory, create a clean detached candidate worktree from the exact inspected base. Do not let the advisory worker edit a live dirty checkout.

For large delegated UI work, use `references/social-platform-advisory-handoff.md` for the packet and handoff pattern.

## Reference-video comparative review

When the owner supplies interface videos or screenshots as design references, treat them as evidence to classify before implementation—not as an instruction to clone a brand:

1. Resolve exact video identity, title, date, and whether each reference is a speculative concept, a shipped product, or an uncertain hybrid.
2. For visual references, inspect sampled frames/contact sheets as well as metadata or transcript. Record concrete observations separately from inferred motion and recommendations.
3. Compare references across navigation grammar, focus/selection behavior, information architecture, identity treatment, overlays, motion, typography/color, and controller affordances.
4. Translate the useful interaction grammar into the target product's own nouns and data model. Console hubs may become social districts; system Guide behavior may become a command deck; game tiles must not automatically become social cards.
5. Reconcile the reference analysis against the live public surface, current source, route inventory, vhost/service/current release, and candidate boundaries. Never infer that a live beta is only a visual mock from a screenshot, or that source presence proves the reference behavior is deployed.
6. Report the result as a side-by-side matrix with: observed reference behavior, beta analogue, deliberately different behavior, and verification evidence.

For a repeatable frame-sampling and comparison worksheet, use `references/reference-video-comparison.md`.

## World threshold: console experience, not keyboard-navigable UI

When the owner says the product does not feel like a world or feels like a badly made keyboard-navigable console imitation, treat that as an information-architecture and interaction-model correction—not a request for more polish. Stop extending the old shell for the new direction and create a separate, reversible candidate workspace. The fresh candidate must establish arrival/orientation, spatial destinations or districts, landmark hierarchy, deliberate foreground selection, transitions, persistent system context, and a Guide/Command Deck layer before backend integration.

Controller support alone is insufficient. The experience should make the user understand where they are, what is nearby, what is selected, how to travel, and how to return without falling back to browser-tab mental models. Preserve keyboard, pointer, touch, reduced-motion, and sound-off access as compatibility paths, but do not let those paths define the product's world model.

If backend/auth/live data is deferred, put it behind a documented adapter seam and label all synthetic content `PREVIEW`/`EXAMPLE`; never imply live identity, presence, counts, or multiplayer state. Translate reference products into Vonix-specific nouns and behavior; do not copy their branding, assets, avatars, or literal identity.

Use `references/console-world-candidate-threshold.md` for the acceptance questions and evidence checklist.

## Product pattern: community world, not feed skin

A strong consolefied social product uses a hub plus districts:

- **Hub/Plaza:** a focused return surface with a short activity preview, next action, communities, presence, and progress; never a chart dashboard or infinite feed by default.
- **Stream/Pulse:** latest, rising, or circle-scoped posts.
- **Post detail/Signal:** a stable URL for one post, comments, reactions, subscriptions, media, and reporting.
- **Halls/Rooms:** long-form discussions and communities.
- **Circles:** friends, requests, online state, privacy, and later community membership.
- **Beacon/Notifications:** grouped, actionable events that deep-link to their target.
- **Profile/Sigil:** identity, progress, achievements, privacy, and controlled public visibility.
- **Arcade/Play:** games or interactive content, with isolated input ownership while a game is active.
- **Tribute/Support:** donation/rank capabilities kept under existing server-enforced business rules.
- **Deck/Settings:** account, security, privacy, input, motion, audio, theme, and safety.
- **External messaging:** deep-link to the canonical messenger; do not clone a second messenger inside the social app.

Keep all old paths as compatibility aliases for a defined transition period. A new visual name is not permission to break bookmarks, integrations, or auth redirects.

## Existing-feature audit

For every current capability, classify it as `KEEP`, `REDESIGN`, `REPLACE`, or `DEFER`, and record the regression risk.

Prioritize contract checks for:

- feed pagination parameters and tab/filter aliases;
- post visibility and friends-only filtering;
- media payload compatibility and upload limits;
- post/comment IDs in edit, delete, report, and deep links;
- notification mark-read routes and target URLs;
- friend-request parameter semantics and emitted notifications;
- profile guest/auth projections;
- external host redirects and auth `next` allowlists;
- forum permission inheritance;
- game save/postMessage protocols;
- donation/rank enforcement;
- cross-subdomain session and logout behavior;
- service-worker cache names and stale assets;
- realtime room scoping for private/friends-only data.

A polished shell with broken aliases, dead controllers, ignored response fields, or missing target IDs is incomplete.

## Controller, keyboard, and focus architecture

Use one explicit focus graph shared by controller, keyboard, mouse, and touch enhancement:

```text
system overlays
→ district chrome
→ collection/grid/list
→ card actions
→ composer/reply text input
```

Required behaviors:

- one focused node with a visible, high-contrast focus ring;
- directional spatial navigation for grids and rails;
- real links/buttons underneath the focus system;
- focus restoration after overlays, route changes, async updates, and deletion;
- browser Back plus controller Back/keyboard Escape semantics;
- deep links focus the referenced record;
- destructive actions use clear confirmation and hold-to-confirm where appropriate;
- typing mode temporarily hands stick/arrow input to the text field;
- game/iframe routes pause the social gamepad loop while active.

A baseline mapping is:

```text
D-pad / left stick  Move focus
South / A           Open or confirm
East / B            Back or close
West / X            Secondary action or reaction
North / Y           Command/search overlay
LB/RB               Previous/next district or shelf
Start/Menu          Settings or card menu
Select/View         Command Deck or recent destinations
Arrows/WASD         Controller movement twin
Enter               Confirm
Escape              Back
```

Make the mapping remappable through settings only after the default path is reliable.

## Motion, sound, and visual quality

Use motion to communicate hierarchy, direction, focus, and state:

- short focus snaps around 120–220ms;
- moderate district transitions around 240–400ms;
- contextual background movement kept subtle;
- selected content receives the strongest visual response;
- overlays preserve spatial continuity and restore focus;
- no perpetual cursor loop, scroll-jacking, or decoration without wayfinding value.

Prefer CSS transforms, opacity, clip/position changes, and the Web Animations API before adding a heavy animation runtime. Avoid WebGL, autoplay video, constant particle layers, and uncontrolled blur without a demonstrated need.

Audio is opt-in:

- one UI sound bus;
- focus, confirm, error, and notification stems only at first;
- no copied console sounds;
- no autoplay before user interaction;
- mute while the tab is hidden;
- default sound off unless the product explicitly chooses otherwise.

`prefers-reduced-motion: reduce` must remove mist, particles, parallax, and nonessential transitions without hiding content or changing the visual theme. Keep a no-motion mode separate from the color-theme system.

## Constructive social progression

Gamification should reward meaningful contribution instead of raw engagement:

- typed reactions/marks with a small closed set;
- quests for helpful comments, welcoming users, finishing threads, or completing real activities;
- persistent achievements/seals in dedicated tables rather than an overloaded integer;
- rising/ranking based on recency, helpfulness, unique viewers, and contribution quality;
- opt-in or privacy-aware standings;
- idempotent, reversible XP;
- no self-rewards, private-only farming, report rewards, or duplicate-content farming.

Do not add algorithmic follower pressure, ephemeral stories, public popularity graphs, in-product voice, duplicate messaging, or public AI comment bots merely to increase activity.

## Safety and data contracts before beta

Before beta, address:

- blocks and mutes across feed, search, circles, notifications, and presence;
- reports that retain `target_type` and `target_id` plus category and reason;
- object-linked notification routes;
- scoped presence and opt-in district/game status;
- first-party or contracted media storage;
- lower image/video caps, MIME/type checks, derivative generation, metadata stripping, and abuse limits;
- CSP hardening and removal of unnecessary inline/script allowances;
- local QR generation for 2FA rather than putting otpauth values in third-party URLs;
- rate limits for posts, comments, reactions, reports, friend requests, and uploads;
- no private/friends-only post leakage through global sockets, search, caches, or public counts;
- no protected Discord/admin/MCP payloads in prompts, logs, screenshots, or candidate artifacts.

Treat source-backed concerns as pre-beta gates, not automatically as confirmed live vulnerabilities until independently reproduced.

## Implementation strategy

Prefer the smallest reversible slice:

1. Contract repair and tests without visual change.
2. Focus graph, keyboard/controller input, overlay traps, and restoration on existing pages.
3. Hub plus stream/post-detail/profile/notifications/friends redesign.
4. Forums, games, support, mobile, and external egress restyle.
5. Constructive progression, communities, blocks/mutes, upload safety, and presence scope.
6. Security, reduced motion, service-worker, loading/error/empty, and route matrix hardening.
7. Candidate preview on an isolated/invite-only beta surface.

Do not start with a framework migration unless measured complexity justifies it. A no-build ES-module application can remain reliable if its state, focus, route, and API boundaries are explicit and tested.

## Advisory-to-build handoff

When a model advisory precedes implementation:

1. Require a complete route/feature inventory, keep/redesign/replace/defer table, contract-drift list, proposed IA, input/motion/accessibility design, data gaps, safety blockers, phase plan, and no-effects statement.
2. Preserve the exact worker session ID, route/model selector, observed model usage, candidate workspace, base commit, packet digest, and durable report.
3. Wait for the owner’s review/approval of the direction before implementation.
4. Resume the same worker lineage only after revalidating scope, candidate identity, data class, route, model, budget, and effect boundaries.
5. If the owner changes the brief materially, create a successor packet/pin; do not reuse the old advisory as if it covered the new scope.
6. Parent Hermes independently reruns build, typecheck, route, accessibility, security, backend-shape, and browser interaction gates. Worker prose, screenshots, or exit status do not accept the candidate.

## Beta and host promotion boundary

A beta hostname is not presumed empty or disposable. Before preview effects:

- inspect the current vhost, proxy/service target, public edge, TLS, current release, rollback release, and whether another product is already served there;
- choose a feature flag, isolated process, or dedicated preview root with explicit production non-interference;
- decide whether beta uses an isolated/copy database or a controlled beta dataset;
- use an invite/staff roster and explicit account gate;
- verify all named routes/assets, auth redirects, cookie scope, CORS, service-worker behavior, privacy headers, unknown routes, uploads, presence, and rollback;
- preserve the current beta release and source until the new candidate is independently verified and separately authorized.

Treat a later host/name move as a separate promotion candidate involving DNS, TLS, canonical tags, cookies, redirects, and rollback. Do not combine it with the UI build.

If cleanup is requested with ambiguous destructive scope, stop. Inventory exact old releases, source trees, services, runtime paths, backups, and logs; preserve current/rollback paths; obtain an exact delete manifest and owner decision. Never delete “the old beta” based on a hostname or a design decision alone.

## Verification gates

A future candidate must prove, at minimum:

- all existing routes and compatibility aliases resolve;
- guest, authenticated, moderator, and blocked states are intentional;
- stream pagination does not duplicate or skip;
- post detail, comments, reactions, reports, subscriptions, and notifications deep-link correctly;
- profile, friends, messenger egress, forums, games, support, and settings remain usable;
- keyboard-only and controller-only journeys preserve focus;
- mouse/touch journeys work with the gamepad loop absent;
- mobile target widths have no horizontal overflow and safe-area clearance;
- reduced-motion and sound-off modes are truthful;
- games do not lose input to the social shell;
- private/friends-only data is absent from guest surfaces and global realtime events;
- blocks/mutes/reports and upload abuse controls work;
- service-worker cache is candidate-bumped and APIs are not stale-cached;
- build/typecheck/lint/tests and backend read-only shape probes pass;
- real desktop/mobile screenshots and browser interaction evidence are candidate-bound;
- beta preview and production remain separately identified.

A build pass, HTTP 200, source presence, active service, or model self-report is insufficient for visual or product acceptance.

## Pitfalls

- **Feed-skin trap:** changing cards, colors, or animation while keeping the same Facebook-shaped information architecture is not a product rebuild.
- **Reference-conflation trap:** a speculative concept reel is evidence of visual intent, not proof of shipped interaction; a shipped reference is evidence of behavior, not permission to copy its branding or content model.
- **Console-copy trap:** copying console colors, avatars, labels, or game-dashboard nouns directly into a social product can produce nostalgia without a coherent community information architecture.
- **Screenshot-only trap:** visual similarity does not prove route compatibility, live data, permissions, focus behavior, or controller ownership; keep a side-by-side evidence matrix.
- **Framework-first trap:** migrating the entire frontend before proving the focus graph and contract repairs expands risk without improving the product.
- **Dead-contract trap:** implementing a new UI against stale client parameters or obsolete messenger routes creates a polished broken surface.
- **Focus trap:** relying on browser tab order alone causes controller movement to jump unpredictably and loses context after overlays.
- **Gamepad-stealing trap:** leaving the social poller active while an embedded game is focused steals controls from the game.
- **Popularity trap:** rewarding raw likes, views, and high-volume posting creates spam and unhealthy social incentives.
- **Presence-leak trap:** broadcasting global online/district/private activity is not acceptable merely because the UI can display it.
- **Upload trap:** hotlinked media and oversized generic upload limits are not a safe social media pipeline.
- **Brand split trap:** leaving backend/platform branding in user-visible chrome creates identity confusion during a redesign.
- **Beta-host trap:** a beta domain may already serve a public product. Inspect live routing before preview or cleanup.
- **Deletion trap:** “old project” or “old beta” is not an exact target. Require a manifest, rollback boundary, and explicit owner scope before deletion.
- **Preview trap:** beta publication is an external effect and browser visual evidence is separate from static build evidence.

## Reporting contract

Normalize the work to:

```text
STATUS=CANDIDATE_COMPLETE|BLOCKED|NEEDS_ESCALATION|FAILED
PROJECT=<social project>
CANDIDATE=<workspace/base/digest>
EVIDENCE=<route inventory, gates, screenshots, reports>
BLOCKERS=<none or exact blocker>
OWNER_ACTIONS=<review, approval, or separately authorized effect>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
```

Hermes owns candidate state, acceptance, and effect records. The worker provides recommendations and candidates only.
