# CORS incident evidence worksheet

Use for browser-only `Failed to fetch` reports against a cross-origin API.

## Required packet

- Page origin: exact scheme/host/port
- API URL: exact endpoint
- Browser method and request headers
- Direct GET status and selected response headers
- OPTIONS status and selected preflight response headers
- Production-origin comparison
- Denied-origin negative comparison
- Middleware/route mount path
- Candidate and pre-change hashes
- Service/readiness and browser read-back paths

## Do not include

- response bodies unless independently known public and specifically needed
- cookies, Authorization, environment values, API keys, or session tokens
- full browser console dumps, full repository trees, or recursive workflow logs
- worker conclusions before an independent verifier's check plan

## Acceptance matrix

| Check | Expected |
|---|---|
| Allowed preview GET | 2xx + exact preview ACAO |
| Allowed preview OPTIONS | 204/2xx + exact preview ACAO + GET/OPTIONS |
| Production origin | prior behavior preserved |
| Denied GET | no ACAO |
| Denied OPTIONS | no ACAO |
| Auth/admin/mutation route | no preview ACAO unless separately pinned |
| Browser | live data rendered; no CORS/JS errors |
