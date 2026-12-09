# SaaS operator-console surface + build strategy (Tectonic Agents)

Net-new patterns from building the Tectonic Agents (Tecton) customer console. For the
mandatory visual-QA loop + playwright-MCP gotchas, see the SKILL.md "Mandatory visual QA"
section and `references/visual-qa-and-deploy-tectonic.md` — this file is the
console-scope + build-strategy companion, NOT a QA duplicate.

## A stats dashboard is NOT the product — build the full operator console

Operator correction (2026-07-12): a read-only usage/activity dashboard is not a
Minecraft/Discord AI-management SaaS. The customer must self-serve EVERYTHING. When scoping
such a product, the minimum surface is:

**Public site:** marketing LANDING at `/` (front door), `/pricing`, `/login`, `/signup`,
`/legal/*`.

**Authed console at `/app/*`** (persistent left-sidebar shell + top bar with org switcher /
usage pill / account menu):
- **Chat** — talk to the agent team; bubbles show which specialist answered + inline
  tool-action cards; quick-prompt chips; per-server context selector.
- **Connections** — Discord + Telegram bot tokens (write-only, masked, "Test connection" +
  status pill), guild/chat id, invite helper; extensible Slack/panel cards.
- **Servers** — list (name/address/version/modpack/health/players/enabled-agents) + add/edit
  as a FULL PAGE (`/app/servers/new`, `/app/servers/[id]`), panel link, per-server agent
  enablement, crash-diff history, read-only console tail, power actions gated by trust tier.
- **Agents** — the specialist agents as toggle cards (orchestrator always-on) + trust tier
  (observe/propose/act) + global safety/trust-gate section.
- **Keys** — managed-key spend meter OR BYOK add/rotate (openai/anthropic/xai, write-only,
  "Test key").
- **Billing** — tier + entitlement, usage-vs-cap meter, PAYG top-up, invoices, upgrade →
  checkout, manage payment method → Stripe portal, cancel.
- **Activity/audit** — filterable agent-action log + crash-diff detail + incidents + export.
- **Settings** — org/profile, team members (subusers: invite/role/remove), account (email +
  verify state + resend, change password, notifications), security (sessions list + revoke +
  **logout-all**, agent tokens, 2FA "coming soon").
- **Onboarding** — first-run MUI Stepper: name org → connect bot → add server → pick
  agents+trust → done → `/app`.

Secrets (bot tokens, provider keys) are ALWAYS write-only + masked, never returned by the API.
Write an authoritative `CONSOLE-SPEC.md` in the project the builder quotes verbatim — it is
the contract that guarantees "nothing missing." (This is exactly the surface an operator means
when they say "make sure nothing is missing that should be in the platform.")

## Landing page ≠ app redirect

A SaaS `/` must be a public marketing page (top nav → hero → proof → agent-team →
how-it-works → isolation → pricing teaser → CTA → footer), NOT a `redirect('/dashboard')`.
Move the app under `/app`; put the marketing page at `/`. For Tecton, locked brand copy lives
in `web-marketing/BRAND-NARRATIVE.md` and MUST foreground "Hermes-powered learning agents";
ban hype words ("revolutionary", "game-changing"). Note `web-marketing/` may be an orphaned
stub (a lone `app/page.tsx`, no package.json) — build the real landing as the `/` route of the
deployable dashboard app, reusing the narrative copy; don't try to run the stub.

## Single comprehensive worker vs. fan-out for a unified UI

Default disjoint build surface → one-big-wave fan-out. BUT a multi-page UI console where every
page edits the SAME shared files (`api.ts`, `__fixtures__/index.ts`, one theme, one
app-shell/sidebar) turns a fan-out into an N-way merge conflict on those hotspots + N slightly
different design dialects. For a COHESIVE customer UI:
1. Parent builds the FOUNDATION first (shared `types.ts` + shell/sidebar + `/app` route
   structure + api/fixtures stubs), commits it → stable contracts.
2. Then hand the whole console to ONE thorough worker with the full `CONSOLE-SPEC.md`, rather
   than fanning out per-page. One design language, zero shared-file conflicts.
Reserve fan-out for genuinely independent leaf surfaces that don't share hot files.

## Mock-first so the whole console is explorable pre-backend

Every new API method gets a matching `__fixtures__/index.ts` entry + goes through the typed
`lib/api.ts` client, with `NEXT_PUBLIC_USE_MOCK` defaulting ON. This lets the entire console be
built, deployed to the real domain, and visually QA'd before the control-plane backend exists;
flip the flag off + wire `/api/` when the backend deploys. Domain types live once in
`src/lib/types.ts` (mirror the control-plane shared types by hand); never redefine enums
per-page. (Trust-gate blocks writing `.env` — ship `.env.example`; mock-default-on means the
build never depends on it.)
