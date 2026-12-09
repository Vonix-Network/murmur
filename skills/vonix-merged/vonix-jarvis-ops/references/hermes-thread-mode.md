# Making a talk lane speak through real Hermes threads

## Native selected-session continuation (current Linux branch)

Inspect `engine/voice_sessions.py`, `dashboard/plugin_api.py` and `dashboard/dist/ui/voice-session.js` in the accepted source before extending selected-session voice. The direct-SessionDB recipe below describes the legacy Jarvis talk/thread lane, not the current selected-session runtime.

- Attach a selected conversation through its original profile's gateway with `session.resume`; submit an actual turn through `prompt.submit`. Native authorization, model/tools, queue and transcript ownership stay there. Do not implement selected-session continuation by copying a transcript or appending beside the gateway.
- Pass the verified HTTP operator subject to `connect_gateway(endpoint=..., subject=...)`. Discovery uses the selected profile's home and an explicit endpoint; no implicit daemon start, socket-UID fallback, global environment swap or fallback to Jarvis's fast brain occurs on refusal.
- Store only the selected profile/session identifiers per browser tab (`sessionStorage`), and pin that target into each request. Selection is an attachment, not a prompt submission; reloads and other tabs must not steal the target.
- Separate HTTP operator discovery from agent-tool access: the installed HTTP chooser opts into operator-scoped discovery, while existing agent tools retain their configured profile allowlist. Never infer tool permission from the chooser's wider listing.
- Treat delivery as a real effect. Inspect the native adapter path and resolve the owner's choice of voice-only versus voice plus the original conversation. Do not generalize one installation's mirroring preference to every session; listing/selecting alone sends nothing.
- Correlate stream events with the exact admission, and do not resend after a lost receipt or replay gap. Approval answers are checked against the current prompt id, kind and execution generation; no automatic approval or unattended flag is introduced.
- Preserve native refusals for unowned legacy, superseded or unavailable sessions. Registered local profiles are not arbitrary filesystem paths or remote machines.

For every candidate, test native attach/submit with explicit synthetic transport fixtures, then reconcile installed and served bytes separately. Mark the actual authenticated continuation, physical audio, playback and messaging-delivery hops independently; none follows merely from a passing fixture or HTTPS capability check.

## Separate plugin host from the conversation target

Hermes core consumes the plugin API query parameter `profile` before invoking the plugin handler. Do not reuse it to choose a conversation's profile: it can route the request to a different profile's plugin host and return `Plugin not found` even though the primary plugin is installed.

1. Inspect both the chooser URL construction and backend parameter signature with `read_file`; bind conversation targeting to a distinct name such as `sessionProfile` on both sides.
2. Inspect native `plugin_request_scope` and `_plugin_route_secret_scope` in the installed Hermes source. Do not infer this boundary from a plugin-only FastAPI fixture that bypasses core middleware.
3. Run the reusable `scripts/probe-profile-query-scope.py` as a separate Python process in the environment containing Hermes. Set `TMPDIR` to the approved scratch root. Verified invocation shape: `terminal(command="PYTHONDONTWRITEBYTECODE=1 python <skill-dir>/scripts/probe-profile-query-scope.py", workdir="<candidate>", timeout=20)`.
4. Require `status: PASS`, the old `profile` query switching the synthetic host, the new target parameter leaving it unchanged, and zero live session reads. The script mocks only the home-binding seams and executes the actual native query parser; it does not prove authentication, DB access or continuation.
5. In browser tests, switch to a non-serving conversation profile and assert that the plugin host remains the serving profile. No plugin copy or credential fallback into each selected profile should be needed.

If the live dialog still fails, compare served chooser bytes with the accepted candidate before suggesting a refresh. A correct staged parameter does not repair an old installed asset.

## Legacy app-owned thread lane

Use the following recipe only after confirming that the app, rather than a native gateway, owns the conversation's writes. It describes the older dedicated talk lane, not a fallback for attaching arbitrary existing sessions.

## Shape that works

- One **active thread per surface**, remembered in `<cache>/thread.json` (`sessionId`, `profile`,
  `title`). The surface is one conversation at a time; everything else is a chooser.
- The thread is **pending** until the first turn: `create()` writes only `{pending: true, title}` and
  `append()` materialises the Hermes session (`create_session` + `set_session_title`) on first use.
  This is what keeps unused conversations out of the owner's history.
- Each turn: `append_message(session, role, content)` for the owner message and again for the reply.
  `ensure_session(session, source="jarvis")` first, so a thread deleted in Hermes does not error.
- History for the model is read back from the thread (`get_messages`), not held in RAM as the source
  of truth. Keep the private JSON store as a *fallback* only, and skip writing it when the append
  succeeded — otherwise the two diverge.
- Switching threads is a pointer write (`thread.json`), never a copy. Anything that copies text into
  a second conversation loses provenance and duplicates history.

## SessionDB calls (verified signatures)

```python
db = hermes_state.SessionDB()
db.create_session(sid, source="jarvis", model=None)
db.set_session_title(sid, "JARVIS · …")          # do this: untitled rows look like stray sessions
db.ensure_session(sid, source="jarvis")
db.append_message(sid, role="user"|"assistant", content=text)   # returns row id
db.touch_session_activity(sid)
db.search_sessions(limit=n, offset=0)             # list (there is no list_sessions)
db.get_session(sid)                               # None when absent -> raise 404, never "empty success"
db.get_messages(sid)                              # all rows; add limit=/latest=True to window
db.delete_session(sid)                            # only for rows proven empty or test-only
db.close()                                        # always, in finally
```

`search_sessions` rows carry `id`, `title`, `source`, `updated_at` as **unix seconds** (sometimes a
float string) and often `message_count`; format timestamps accordingly instead of assuming ISO.

## Profile scoping

- Address profiles from the Hermes **root**: `HERMES_ROOT/profiles/<name>`. A profile-scoped process
  sets `HERMES_HOME=<root>/profiles/<name>`, so naive `HERMES_HOME/"profiles"/name` builds
  `<root>/profiles/<name>/profiles/<name>` and fails with "Named profile home does not exist".
  Unwrap one `profiles/<name>` level.
- Read another profile with `hermes_constants.set_hermes_home_override(<profile home>)` around the
  `SessionDB()` construction, and reset it in `finally`. Never let the browser choose an arbitrary
  path — validate the name against an explicit allowlist and reject the rest with 400.
- Missing session → **404**. Missing profile → **400**. Nothing else: a silently empty transcript is
  indistinguishable from a deleted conversation.

## Honesty and limits

- Return `count`, `totalInSession` and `truncated` so a UI can say "showing the last N of M".
- Read uncapped by default (`get_messages(sid)`); bound what reaches a *model* with the model's turn
  window, not by discarding rows. Trimming the record is a data decision, not a prompt decision.
- Transcripts are dominated by tool rows. Map only `user`/`assistant` when seeding another
  conversation, and say how many turns were actually carried over.

## Hygiene

- Empty `jarvis_*` sessions accumulate when a surface creates a session on open instead of on use.
  Materialise lazily (above) and audit before deleting: print id, message count and a content prefix,
  then delete only rows that are empty or recognisably test data. A row with real owner messages may
  simply be untitled — rename it instead of removing it.
