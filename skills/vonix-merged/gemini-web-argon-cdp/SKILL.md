---
name: gemini-web-argon-cdp
description: Reach Gemini web models (Argon) via browser CDP.
license: MIT
author: Venix Agent
version: 0.1.0
category: devops
---

<!-- provenance: hermes-oro:devops/gemini-web-argon-cdp sha256:2c15c9defe26ad00; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Gemini web-app models over CDP

Reach models available to a Google **subscription in the Gemini app** but not exposed
through Antigravity or the API. Worked example: **Gemini 4 Argon**.

## Entitlement facts (verified 2026-10-13, primary sources)

- Argon is **Google AI Ultra in Antigravity** (desktop + CLI), **Pro and Ultra in the
  Gemini app** and AI Mode.
- Consequence: with AI Pro, `agy models` will never list Argon. That is an entitlement
  gap, not a misconfiguration. Do not attempt to "fix" the CLI.
- Gemini CLI / Code Assist IDE extensions stopped serving Pro/Ultra/free on 2026-06-18;
  Antigravity CLI replaced them. The Gemini app is the subscription-funded web surface.
- API access is **pay-per-token** ($2/$10 per Mtok intro to 2026-11-30), not subscription.

## Hard prerequisite: a non-default profile directory

Chromium **136+** (Edge 154/155 included) **ignores `--remote-debugging-port` when the
browser uses the default data directory.** It must be paired with a non-default
`--user-data-dir`. This is a deliberate anti-cookie-theft change, not a bug.

Therefore a CDP lane **cannot** use the owner's everyday profile. Use a dedicated,
persistent profile directory; sign in once and the session, chat history, uploads and
model-picker choice persist there. Say this plainly to the owner — it reads as a
limitation until you explain that continuity is preserved.

## Procedure

1. Write the launcher to the Windows Desktop (CRLF line endings, see pitfalls).
   Visible launcher for the one-time sign-in:

```bat
set "PROFILE=%USERPROFILE%\gemini-web-profile"
set "EDGE=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" goto noedge
start "" "%EDGE%" --user-data-dir="%PROFILE%" --remote-debugging-address=127.0.0.1 ^
  --remote-debugging-port=9222 --no-first-run --no-default-browser-check ^
  "https://gemini.google.com/app"
exit /b 0
:noedge
echo Edge not found at: %EDGE%
pause
exit /b 1
```

   Headless variant: add `--headless=new --disable-gpu`, and first stop any Edge holding
   that profile, scoped to that profile only:

```bat
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*gemini-web-profile*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
```

   Only one Edge may hold the profile directory at a time. Close the visible one before
   starting headless, or the headless launch silently attaches to the existing instance.

2. Owner signs in to Google in that window, opens `gemini.google.com/app`, and picks the
   model once.

3. Verify reachability from WSL:

```bash
python3 -c "import urllib.request,json; d=json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json/version',timeout=6).read()); print(d.get('Browser'))"
```

4. Drive it with Playwright `connect_over_cdp('http://127.0.0.1:9222')`, reusing
   `browser.contexts[0]` and the existing Gemini tab. Select the model by clicking the
   picker, then the entry matching `/^argon/i`, then send with
   `keyboard.type(...)` + `keyboard.press('Enter')` on the `[contenteditable]` box.

5. **Prove it with a response, not a plan.** Send a fixed sentinel prompt
   (`Reply with exactly this token and nothing else: ARGON_WEB_OK`) and assert the exact
   reply. Capture the picker state before/after as evidence that the model really
   changed. A model name appearing in a picker is not proof the lane works.

6. Read replies by polling the last `model-response` / `message-content` node until its
   text is stable for 3 consecutive polls (~2s apart). Gemini streams, so a single read
   returns partial text.

7. **File uploads work** and are the reason to prefer this lane over cookie copying.
   Verified sequence — the obvious approach does NOT work, so follow this order:

   1. Click the composer (`rich-textarea [contenteditable="true"]`).
   2. `page.click('button[aria-label="Upload & tools"]', force=True)`. The control is
      labelled **exactly** `Upload & tools`; a `[aria-label*="upload"|"file"|"attach"]`
      matcher instead hits sidebar chat items like `More options for <chat title>` and
      silently does nothing useful.
   3. Only *after* that click do `input[type="file"]` elements exist. Querying the DOM
      before opening the menu returns **zero inputs** — the composer is lazy-mounted.
      Two appear: one accepting documents (`.txt,.pdf,.doc,...`) and one accepting
      `image/*`. `set_input_files()` ignores the `accept` filter, but pick the matching
      input so Gemini routes the file to the right parser.
   4. `force=True` is required: a transparent `cdk-overlay-backdrop` from the model picker
      otherwise intercepts the click and Playwright retries until it times out.

   Contact sheets are a good fit: 51 card images become 2 stacked grids of ~28 at
   300x447 per cell. Keep them under ~2 MP — image tokens scale with resolution and
   dominate the cost of the turn (see quota economics).

8. **Long-form jobs**: run as a tracked background process with incremental capture.
   Write the growing reply to disk on every poll (never only at the end) and append a
   timestamped progress log, so a timeout or UI stall does not lose the run. Type the
   brief in ~1500-char chunks; a single huge paste can be dropped by the editor.

9. **Do not hold a second CDP `evaluate` against the same tab while a generation is
   streaming** — the call blocks and can exceed a 180s timeout. Have the owning job print
   what it needs instead of probing alongside it.

## Selecting the model, and reading quota correctly

Verified DOM (2026-10-13):

- Picker button: `button[aria-label*="Open mode picker"]`; current model is the text of
  `span.picker-primary-text`.
- Options: `gem-menu-item[role="menuitem"]`.
- Header layout is `span.ce-message-actions > button[aria-expanded] > span.picker-primary-text`.
  Scanning `document.querySelectorAll('*')` for a model-ish string is a trap: it matches
  `window.WIZ_global_data` (a 140k-char JS payload) and the wrong sidebar entries.
- A `--max-minutes` timeout does **not** stop a browser-side generation. It keeps running,
  consuming quota. Kill before relaunching.

### Quota is an attribute, not an error

A rate-limited entitlement renders as `gem-menu-item` with `aria-disabled="true"` and the
label `Limit resets <weekday> <time>`. **Clicks on it are accepted by the DOM but never
commit** — every synthetic strategy (JS `.click()`, dispatched pointer/mouse sequences,
real `mouse.click()` at the element's box, focus+Enter, Playwright `locator.click()`)
produces no state change and no error.

So a model that will not switch is almost always **quota, not a bad selector**. Read
`aria-disabled` and the reset label, then report it — do not retry blindly, and never fall
back to whatever model happens to be selected. A mis-selected default (observed: the
cheapest tier, `3.5 Flash-Lite`) silently quality-degrades an entire pass.

Diagnostic order when a switch fails: (1) is the target `aria-disabled`? (2) is the reset
time in the future? (3) only then suspect selectors.

### Quota economics — the real constraint, and how to spend it

`https://gemini.google.com/usage` reports the live numbers. Read it before claiming
anything about quota. It shows two separate budgets:

- **Current usage** — a ~5-hour rolling window, e.g. `100% used / Resets at 9:57 PM`.
- **Weekly limit** — a separate cap, e.g. `20% used / Resets Oct 14 at 4:57 AM`.

All advanced models share the *one* current-usage pool: Flash, Pro and Argon report the
identical reset time. Only a cheap tier (observed: `3.5 Flash-Lite`) is unmetered. So the
wall is the 5-hour window, not the model.

Cost is dominated by **input**, not output. A review pass carrying a 25 KB data digest,
a 29 KB doc bundle, a 48 KB source file and two ~2 MP contact sheets is roughly 30 K
input tokens — and that whole payload is re-sent on every turn of the conversation.
Practical consequences:

- **Send reference material once, then continue the same conversation.** Re-uploading, or
  starting a new chat, re-bills the entire payload and re-derives context the model
  already had.
- **One focused pass per window**, not several speculative ones. Windows roll ~3x daily.
- **Route mechanical work to the unmetered tier** (reformatting, extraction, templating)
  and reserve the metered pool for actual judgment.
- Report the split honestly to the owner: a subscription allow-ance sized for a human
  chatting is not sized for bulk agent review, and a pay-per-token API route is usually
  far cheaper for that shape of work.

## Multi-turn work: continue the conversation, and never accept the wrong model

Two failure modes, both silent, both hit in practice:

- **Do not navigate to `/app` between passes.** That starts a new conversation and
  discards everything the model had accumulated, forcing it to re-derive context from the
  files. Clear overlays in place (`Escape`, remove `.cdk-overlay-backdrop`) rather than
  reloading. Make "continue current chat" the default and a new chat opt-in
  (`--new-chat`).
- **Abort if the model picker does not read the model you asked for.** A fresh page can
  reset the picker to the default (observed: Flash-Lite). A logged warning is not enough —
  return a non-zero status and send nothing, or an entire pass is silently produced by the
  wrong model.
- Bullet characters are dropped when typing, so a bulleted brief arrives with its line
  breaks collapsed and reads as truncated. Send numbered lists, or plain prose.

## Working with a model that cannot read files

Argon in the Gemini web app cannot read the filesystem. Do not promise "review the repo".
Instead: paste file contents into the chat on request, or build digests (contact sheets,
CSVs, tree listings) and **upload them as files**. Ask the model which files it wants
next; deliver in stages rather than one enormous prompt. Apply its edits on the real
files yourself and feed back the gate results.

## Pitfalls

- **`)` inside a parenthesised `IF` block breaks cmd parsing.** An `if exist ( ... )` block
  containing `Program Files (x86)` closes early and cmd then tries to execute
  `\Microsoft\Edge\Application\msedge.exe`. Use `goto`-based flow, never wrapped blocks,
  in any .bat that touches a `(x86)` path.
- **`.bat` must have CRLF line endings.** Write with `newline="\r\n"` from Python.
- **`timeout /t N` fails with "Input redirection is not supported"** when the script's
  stdout is piped. Cosmetic, but it looks like a fatal error in a captured log — use
  `ping -n 3 127.0.0.1 >nul` instead when output may be redirected.
- **Line-continuation `^` inside `start`** is fragile. Flatten the CLI onto one line.
- **A leftover overlay swallows every click.** An image lightbox or transparent
  `cdk-overlay-backdrop` from a previous upload stays mounted in `.cdk-overlay-container`
  and intercepts pointer events, so the next click retries until Playwright times out
  with a confusing "subtree intercepts pointer events" log. Dismiss in place — `Escape`,
  then remove `.cdk-overlay-backdrop` nodes and neutralise `.cdk-overlay-container`
  pointer events — rather than navigating away (navigation discards the conversation).
- **Do not scan all elements for a model-ish string.** `document.querySelectorAll('*')`
  filtered on `/argon|gemini|flash|pro/` matches `window.WIZ_global_data`, a ~140 K-char
  JS payload, and sidebar chat titles. Scope the query to the header/picker elements.
- `.bat` files land mode 777 on `/mnt/c`; that is normal for the Windows filesystem.
- Do not reuse the owner's default profile even if he asks — 136+ refuses, and it would
  expose his everyday cookies on an open port.

## Security boundary (state this to the owner, unasked)

- While the debug Edge runs, **any process running as the user on that machine can drive
  that browser** without a prompt. Inherent to CDP.
- Bind loopback only (`--remote-debugging-address=127.0.0.1`).
- The lane is **unofficial** — it rides Gemini's internal web RPC against Google's ToS
  preferences and can break on any UI change. Keep it for internal agent use; do not let
  production apps depend on it.
- Prefer this lane over copying `__Secure-1PSID` / `__Secure-1PSIDTS` cookies: the
  browser owns the session, the agent never handles a credential, and uploads work.

## WSL note

Windows loopback is reachable from WSL only in **mirrored networking mode**
(`wslinfo --networking-mode` -> `mirrored`). Check this before promising the lane.
