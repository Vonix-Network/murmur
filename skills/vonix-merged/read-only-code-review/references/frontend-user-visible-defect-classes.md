# Frontend user-visible defect classes (build-green, typecheck-green, wrong to the user)

These defects pass `tsc --noEmit` and `next build` cleanly, yet render garbage or
break behavior for the actual user. The type checker cannot catch them because the
types are correct — the *values* or *contracts* or *layout* are wrong. A reviewer
finds them by grepping the specific sites below and reasoning about runtime values,
not by trusting a green build. All five recurred in one Tectonic Agents dashboard
session, each user-reported AFTER "it builds" — which is the tell that green-build
was being mistaken for correct.

The meta-lesson: **a passing build is not visual/behavioral proof.** Pair every
"it compiles" with either a real browser screenshot pass (see delegating-parallel-builds
`references/parent-live-verification-money-path-first.md` §Visual QA) or a live
drive of the exact user flow. When the user keeps finding bugs a review missed,
switch the reviewer's mandate from "audit your slice" to "grep these classes
codebase-wide and list every hit."

---

## 1. Divide-by-zero → `NaN%` / `0 / 0` / `$NaN` / `Infinity`

**Where:** any metered/quota/usage/percentage/progress UI. `used / cap * 100`,
`spent / budget`, `done / total`, projected%, delta%, gauge `value`, `LinearProgress value`.

**Why it ships:** the denominator is legitimately 0 for some plan/state (a BYOK/
unlimited tier returns `cap = 0`; a fresh account has `total = 0`). `0 / 0 = NaN`,
`n / 0 = Infinity`. `NaN.toFixed(0)` → `"NaN"`, and it renders literally.

**Grep:**
```
/ *\w+.*\* *100          # percentage math
\.toFixed\(               # formatted numbers that could be NaN
/ *(cap|total|max|budget|denominator|count)   # ratios
Math\.round\(.*\/         # rounded divisions
```

**Semantic fix (not just a guard):** `denominator === 0` usually means "not
applicable / unlimited", NOT "0%". Show `—` or `Unlimited`, hide the bar, and give
honest copy ("bring-your-own-key — not metered") instead of a misleading 0% gauge
with a false "0 remaining / hard-stop armed" message. Centralize ALL the math in ONE
helper (e.g. a `capUsage(used, cap): {metered, pct, ratioLabel, pctLabel, remaining}`)
that clamps inputs with `Number.isFinite`, returns `metered:false` when `cap <= 0`,
and is imported by every surface — so no page can reintroduce the raw division. Then
grep confirms zero remaining raw `/ cap` sites.

## 2. API response field-name mismatch (client reads the wrong key)

**Where:** every `const res = await api.foo(); ... res.someField` where `someField`
must match the JSON the endpoint actually returns.

**Why it ships:** the TS type says `{ token: string }` but the backend returns
`{ session_token: string }`. Reading `res.token` yields `undefined` (typed as
`string` by the lying interface), which is stored and sent as `Bearer undefined` on
the next call → **401**. The user sees the page flash then bounce. Typecheck is green
because the interface, not the wire, defines the shape.

**Grep / method:** for each `api.*` method, compare the destructured fields against a
LIVE response (`curl` the endpoint, or read the backend handler's serialize struct).
Normalize at the client boundary: `return { token: res.session_token, email: res.email }`
so the rest of the app stays consistent, and keep a `AuthResponse` type mirroring the
real wire shape distinct from the app-facing `AuthResult`.

**Companion fix — "logged out but still here":** a stale token in `localStorage`
survives a failed logout. Add `handleAuthError(err)` that, on a real 401
(`err.status === 401 && !err.path.includes('/auth/')`), clears the session and
`window.location.assign('/login?expired=1')`. Wire it into every authed page's catch
so an expired/invalid session self-heals to the login screen with a calm notice
instead of a stuck error.

## 3. Raw error codes / backend strings shown to users

**Where:** any `catch (err) { setError(err.message) }` or
`setError(err instanceof ApiError ? err.message : '...')`.

**Why it's bad:** users see `Request failed (401)` — developer-speak, scary, useless.

**Fix:** one `friendlyError(err, context?)` mapper is the single source of user-facing
error copy. Map by `status` + `kind` (network/invalid-response) + path context
(login vs signup) to calm human sentences ("That email or password doesn't match an
account…", "Too many attempts. Please wait a minute…", "This feature isn't available
yet — we're still building it!" for 503 stubs). Never leak status numbers, stack
traces, or backend internals. Grep `err\.message`, `` `Request failed` ``, and every
`catch (err)` that surfaces `.message` directly; route them all through the mapper.

## 4. Dead links / no-op controls

**Where:** `<Link href=...>`, buttons, toggles, forms.

**Symptoms:** a `Forgot password?` that links to the current route (reloads the page),
a button with no `onClick`, a toggle whose change never persists to the backend, a
"Save" that swallows the API error and removes the local row anyway.

**Grep:** self-referential `href` (a link on `/login` pointing to `/login`), controls
with no handler, `.catch(() => {})` that hides mutation failures. Fix: either wire the
real action, or make the control HONEST (disabled + "coming soon" / "contact support")
rather than a link that pretends to work. Don't ship a control that lies about being
functional.

## 5. `position: sticky` silently defeated by an ancestor

**Where:** fixed nav rails, sticky headers, floating sidebars.

**Why it ships:** `position: sticky; top: 0` works ONLY if no ancestor establishes a
scroll container (`overflow: hidden/auto/scroll`) or the sticky element's containing
block scrolls with the content. A parent `overflowX: 'hidden'` or a flex row with
`minHeight` (not fixed height) defeats sticky — the rail scrolls away with the page.
The build is fine; the CSS is subtly wrong.

**Bulletproof fix:** use `position: fixed` (pinned to the viewport, immune to ancestor
overflow) and offset the main content column by the rail width
(`ml: { md: '${RAIL_W}px' }`). Don't keep tweaking sticky — fixed + margin is the
robust pattern for a persistent rail. Verify by scrolling a genuinely long page in a
real browser, and confirm content isn't hidden under the fixed element.

## 6. Fail-honest UI — controls that claim success they didn't achieve

This is the #1 source of \"you shouldn't have to report bugs\" complaints, because
the UI *actively lies*: a green \"Saved!\" toast appears while the operation failed
or never happened. Three sub-patterns, all build-green and typecheck-green:

**6a. Swallow-and-mutate-anyway.**
`await api.remove(id).catch(() => {}); setRows(r => r.filter(...)); setToast('Removed')`.
The `.catch(() => {})` eats the failure, then the UI mutates + toasts success
unconditionally. Grep: `\.catch\(\(\) => \{\}\)`. Every hit is suspect.

**6b. `try` / `finally` with no `catch`.**
`try { await api.save(); onSaved(); } finally { setBusy(false); }` — a thrown error
propagates unhandled: nothing shown to the user, an uncaught promise rejection in the
console, and the busy spinner clears as if it succeeded. Grep `finally` blocks and
confirm each has a sibling `catch` that surfaces the error.

**6c. Pure-fake handler.** `onClick={() => setToast('Password updated')}` with NO API
call at all (and often the input fields aren't even wired to state). Grep every
`setToast\('`, `setMsg\('`, `notify\('` and verify a preceding *awaited* call whose
success gates the message. The password-change and notification-prefs cases are
security-relevant — the user believes they changed their password; nothing happened.

**Fixes:**
- Only mutate UI state and show success AFTER the call resolves successfully.
- On failure: `if (handleAuthError(err)) return;` then a real error toast via
  `friendlyError(err, 'removing the member')`. Give the toast an error variant
  (red) distinct from success (add a `toastKind: 'success'|'error'` state).
- **Optimistic updates MUST revert on failure:**
  `const prev = state; setState(next); try {...} catch { setState(prev); ... }`.
  Applies to toggles (PAYG, agent-enable), row removals, inline edits.
- If the backend endpoint genuinely doesn't exist yet, make the control HONEST —
  `disabled` + \"(coming soon)\" — never a fake success. A stub that returns 503
  should surface \"This feature isn't available yet\", not a green checkmark.

## 7. Multi-step wizard that persists nothing (dead-end flow)

**Where:** onboarding / setup wizards with a final \"Finish\" / \"Go to console\" button.

**Symptom:** the button is just `router.push('/app')` — every value the user
carefully entered across N steps (org name, bot token, server address, agent
selection) is silently discarded. The wizard *looks* complete but saved nothing.

**Grep/method:** read the final step's button handler. If it only navigates, it's
broken. Fix: wire a `finish()` that persists each collected piece via its real
endpoint (org→saveOrgProfile, bot→saveConnection, server→saveServer), best-effort
and ordered, with per-step error surfacing; block navigation only on the REQUIRED
step failing, and report which optional pieces couldn't be saved (\"saved your org,
but couldn't save the bot connection — add it from the console\").

## 8. Fixtures / fabricated data leaking into production render

**Grep:** production (non-`__fixtures__`, non-`api.ts`) files importing
`from '@/lib/__fixtures__'` or `mock*`. A form rendering its options from
`mockAgents` ships test data to real users. If the data is actually stable PRODUCT
data (a fixed agent roster), promote it to a real `lib/<x>.ts` constant; otherwise
fetch it live. Also flag hardcoded fake defaults
(`useState('https://docs.ashfall.gg\\n...')`) — they look like real user data and
mislead. Note: `api.ts` importing fixtures behind a `useMock()` gate is fine — that's
the intended mock/live switch, not a leak.

---

## Reviewer discipline for this class

- Grep the class codebase-wide and list EVERY hit with `file:line`, not a sample.
- For computed values, reason about the zero/null/empty state explicitly — "what does
  this render when the account is brand new / on the unlimited tier / has no data yet?"
- Distrust "it builds" as evidence of correctness for anything user-visible. Require a
  real render (screenshot or live drive) of the empty state, the zero state, and the
  error state — those are where these defects live.
- When one instance is found (e.g. one NaN gauge), assume siblings exist and grep for
  the whole class before declaring done — the same feature usually has 3+ copies of the
  same division across pill/gauge/detail views.
