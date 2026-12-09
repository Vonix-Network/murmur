# Live review dashboard deployment

`tectonicagents.net` currently serves as the owner's live review/test environment before the initial dedicated-server migration. A safe, verified dashboard-only change requested for review should be deployed there unless the owner says otherwise; stopping at Git push while the public route remains 404 is incomplete.

This does not authorize database migrations, billing activation, credential changes, control-plane mutation, destructive actions, or broad production effects.

## Procedure

1. Pin the exact candidate commit and build from a clean `git archive` or worktree, never from unrelated dirty working-tree state.
2. Build with `NEXT_PUBLIC_USE_MOCK=0`. Verify the intended route exists in `.next` and record `BUILD_ID`.
3. Obtain the risk-required independent gate. If the active Hermes face is temporarily G0I Sol because Grok is unavailable, do not ask Sol to verify itself; use a separate data-class-approved Sonnet execution.
4. Assemble `.next/standalone`, `.next/static`, and `public` in a fresh stage. Reject accidental `.next/static/static` nesting.
5. Preserve a timestamped `/opt/tecton-dashboard.bak-*`, atomically swap the stage into `/opt/tecton-dashboard`, and restart only `tecton-dashboard`. Automatically restore the backup if readiness fails.
6. Prove local and public HTTP 200 for the changed route plus `/`, `/pricing`, `/status`, and `/api/healthz`. Probe several referenced static chunks, browser console, and responsive rendering.
7. For scroll-reveal pages, scroll through every section and inspect computed visibility/opacity. A screenshot taken before intersection observers fire can falsely report missing content; DOM state plus section-by-section scrolling is stronger acceptance evidence.
