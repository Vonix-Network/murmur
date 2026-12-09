# Fail-honest UI patterns (Tecton dashboard)

The owner's hard rule: **the deliverable is a working artifact backed by real results — never a fake-success message.** These are the concrete anti-patterns found and fixed this session, with the fix shape. Apply them proactively when auditing or building any dashboard page.

## The central helpers

Build/keep two helpers in the API/auth layer and route ALL error handling through them:

- `friendlyError(err, context)` — maps `ApiError` status + a human context string to customer-facing copy. Examples:
  - 401 login → "That email or password doesn't match an account. Double-check and try again — or create an account if you're new."
  - 409 → "An account with that email already exists. Try signing in instead."
  - 429 → "Too many attempts. Please wait a minute, then try again."
  - network → "We couldn't reach our servers. Check your internet connection."
  - 503 (stubbed feature) → "This feature isn't available yet. We're still building it — hang tight!"
- `handleAuthError(err)` → if 401, clear the stale session and redirect to `/login?expired=1` (shows a calm "Your session expired, please sign in again" banner). Returns true if it handled it so the caller can `return` early. Fixes the "logged out but still here" stale-token bug.

Standard catch shape on every authed page:
```
.catch((err) => { if (handleAuthError(err)) return; setError(friendlyError(err, 'loading X')); })
```

## Anti-pattern 1: raw error string shown to user

`Request failed (401)` is dev-speak. Never show `err.message` raw. Route through `friendlyError`.

## Anti-pattern 2: swallow-and-mutate-anyway

```
// WRONG — shows "removed" even if the call failed, and removes the row optimistically
setRows(rows.filter(...));           // optimistic
await api.remove(id).catch(() => {}); // swallowed
setToast('Removed');                  // always fires
```
```
// RIGHT — mutate UI ONLY on success; revert on failure
const prev = rows;
setRows(rows.filter(...));            // optimistic
try { await api.remove(id, token); setToast('Removed'); }
catch (err) { setRows(prev); if (handleAuthError(err)) return; setToast(friendlyError(err,'removing X'),'error'); }
```

## Anti-pattern 3: fake success with NO api call

```
onClick={() => setToast('Password updated')}   // WRONG — no API call, and password fields not even wired
```
Password-change claiming success while doing nothing is a security-relevant LIE. If there's no backend yet: disable the control + label it "(coming soon)" and say plainly it won't persist. Do the same for any "Save preferences" / "Save sources" button with no endpoint.

## Anti-pattern 4: server-power/mutation claiming success on {ok:false}

A stub that returns `{ok:false}` (or a stub that returns success without acting) must NOT show "command sent". Check the `ok` flag; if the feature is a known stub, the message must be honest ("not available yet"), not a fake confirmation.

## Anti-pattern 5: dead links / no-op handlers

`href="#"` with `onClick={preventDefault}`, or a link pointing at its own route (`Forgot password?` → `/login` reloads the page). Either wire it to the real destination (e.g. the Discord Developer Portal URL) or make it an honest disabled/"coming soon" state. Never leave a clickable-but-dead element.

## Anti-pattern 6: fabricated default data

Hardcoded placeholder domains ("ashfall.gg"), fixture imports in production components. Clear the fake defaults; replace fixture imports with real constants or gate behind `useMock()`.

## Audit method

Grep the whole dashboard for the bug classes:
- `\* 100|toFixed|/ [a-zA-Z]` → NaN/divide-by-zero candidates (route through the single cap/ratio helper)
- `catch\(\(\) => \{\}\)` → swallowed errors
- `setToast\('|setMsg\('` with no preceding `await api.` → fake success
- `href="#"|onClick=\{\(\) => \{\}\}|coming soon` → dead links / stubs
- `from '@/lib/__fixtures__'` in `.tsx` under `app/` → production fixture imports

Then verify each fix with `npx tsc --noEmit` and a real browser pass (accessibility snapshot + a vision screenshot check for residual `NaN`/`undefined`/`$NaN`/`0 / 0`).
