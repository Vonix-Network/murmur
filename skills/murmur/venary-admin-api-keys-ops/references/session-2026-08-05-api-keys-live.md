# Session 2026-08-05 — API keys page live path

## Context
Owner needed WOB on MC server list → needed Venary PAT → API keys page failed load; Mint grey. Owner declined Hermes config-command track and chose default: fix dashboard, owner mints PAT.

## Root cause
Venary PID started **2026-08-04 19:45 UTC**. API-key candidate files mounted **~2026-08-05 04:51**. Stale process → list error. Mint grey because scopes never loaded (`selectedScopes` empty), not a separate role-picker defect.

## Fix that worked
1. `systemctl restart venary` → new PID, ActiveEnter ~06:24 UTC
2. Authenticated probe: list 200, scopes 200 (28 scopes, includes `discord.configure` + `infra.mcp_invoke`), mint 201 + revoke 200
3. UI harden `admin-mui/src/pages/ApiKeys.tsx` (scopes error / empty / select-hint)
4. `npm run build` → `admin-mui/dist` ~06:26 UTC

## Owner corrections to keep
- Stop allowlist archaeology when asked; owner gate ≠ general allowlist.
- “Was work done?” = live enablement audit, not candidate files.
- PAT never in Discord; reply **PAT set** after host-side store.
