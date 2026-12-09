# Visual QA + containerized deploy — Tectonic Agents (worked example)

Session detail behind the "Mandatory visual QA" section and a reusable deploy pattern for a
Next.js + Rust/Postgres SaaS. Context: Tectonic Agents dashboard (`/root/DEV/tectonic-agents`,
obsidian + molten-amber + fault-line brand). Owner directive verbatim: *"Nothing in this company
website/app will be half-assed. We are aiming for the best possible user experience across all
devices."*

## The visual-QA loop that was run
1. `cd dashboard && NEXT_PUBLIC_USE_MOCK=1 npm run dev` (background, watch for "Ready in").
2. curl each route for the HTTP code (`/` 307→/dashboard, `/login` 200, etc.).
3. Per viewport: `mcp__playwright__browser_resize` → `browser_navigate` → `browser_take_screenshot`
   to an ABSOLUTE path under `/tmp/.playwright-mcp/`. Bare filenames are rejected
   ("outside allowed roots"). Playwright-MCP is a distinct browser instance from `browser_navigate`.
4. `vision_analyze` each PNG with a senior-designer prompt; deliver via `MEDIA:<path>`.

## Design-lead findings that recurred (baseline before polish)
**Login/signup:** lonely centered card in black void at 1440 (→ two-column split ≥1024);
label-as-placeholder (→ persistent floating labels); no focus ring / error state / password
reveal / "Forgot password?"; verify WCAG AA on gray subtitle + amber link; ≥44px touch targets on
mobile; fault-line motif randomly clipped / colliding with card edge; favicon 404.

**Pricing (biggest gaps):** no checkmarked feature lists → tiers not comparable; badges mixed
three meaning-categories (capability / usage cap / "Most popular") → standardize (cap as a
consistent metadata line under every price, badge slot reserved for "Most popular" only); baseline
drift across cards → shared row grid; low-contrast secondary CTAs (dark-on-dark looks disabled);
no monthly/annual toggle; uneven vertical whitespace (feature lists fill it).

**Dashboard overview:** fills only top ~45% of the fold at 1440 (reads unfinished) → add daily
usage area chart (MUI X Charts) + recent-activity timeline; KPI subtexts mismatched (ratio vs.
same-number-long-form vs. config attribute) → normalize + add ▲/▼ trend deltas; arbitrary orange
top-border on one card implying a false selected/alert state → explain or remove; ACTIONS card and
"Action cap" meter duplicate the same 6,842/11,000 → merge/differentiate; header status pills
ungrouped (health vs. role/config equal weight) → group/label; thin nav chrome (2 items, tall bar,
no org switcher/avatar) → flesh out.

Verdict pattern: brand *bones* were strong (motif tied to meaning, amber CTA emphasis, price
typography), but content-thinness + template tells kept it out of "premium." The fixes are
structural (charts, feature lists, floating labels), not cosmetic.

## Reusable containerized-deploy pattern (Postgres RLS + Rust + Next.js + Caddy)
- **docker-compose** services: postgres (16), control-plane (Rust), dashboard (Next standalone),
  caddy (auto-HTTPS reverse proxy: `/api/*`→backend prefix-stripped, else→dashboard).
- **Two-role Postgres bootstrap** via `docker-entrypoint-initdb.d`: an init script creating
  `<app>_admin` (BYPASSRLS: migrations/auth/provisioning) + `<app>_app` (NOBYPASSRLS: RLS-enforced),
  with `ALTER DEFAULT PRIVILEGES FOR ROLE <app>_admin ... GRANT ... TO <app>_app` so later
  migrations' tables auto-grant row DML. Backend must fail-closed if the tenant role is
  superuser/BYPASSRLS.
- **Init-script permission gotcha (bit me):** the postgres image runs `.sh` init scripts as uid
  999. A root-owned `-rwx--x--x` (or `-rw-------`) mount → `Permission denied` (whether exec'd or
  sourced) because 999 can't read it. Fix: `chmod 0644` the init script so it's world-readable;
  the entrypoint then SOURCES it (env vars like the role passwords are available). Do NOT rely on
  the executable bit surviving the bind mount. Pass the role passwords into the *postgres* service
  env (not just the app service).
- **Migration-file permission gotcha:** a multi-stage image that `COPY`s migrations as root then
  runs as an unprivileged user → migration runner hits `Permission denied` reading `*.sql`. Fix:
  `COPY --chmod=0644` the files AND `chmod 0755` the containing dirs so the runtime user can read
  + traverse.
- **Bind address:** the backend defaults to `127.0.0.1` (a security hardening). Inside a container
  its network namespace is private to the compose network, so override to `0.0.0.0` via an env var
  (`TECTON_BIND_ADDR`); only Caddy's 80/443 are published to the host — never the backend port.
- **Secrets:** `.env.example` committed; real `.env*` gitignored (`.env.*` + `!.env.example`).
  Compose `${VAR:?}` required-var guards fail fast when a value is missing — good.
- **Proof, not claim:** brought the stack up, confirmed all 5 migrations applied + role assertion
  passed in logs, then hit `/healthz`, `/auth/signup`, `/auth/login` from a `curlimages/curl`
  sidecar on the compose network — all live-verified before calling it done.
