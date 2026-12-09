# Downstream compat notice (forwardable)

Use when pack authors or server admins outside the project need to act on an incompatibility.
Write it so it can be pasted into someone else's Discord/ticket with no edits: no internal
incident narration, no hashes, no tool chatter, no blame. Keep the affected pair, the symptom
(including what is NOT broken), the one-line cause, the ranked workarounds, and any
precondition that decides whether they are affected at all.

```
Heads-up for pack authors on <MC version> <loader>:

Affected: packs shipping <mod A> <version> together with <mod B> <version>.

Symptom: <what the operator sees, verbatim-error included>. <State plainly whether data is at
risk — e.g. "your world still saves first; this is not data loss">. <Mention any player-side
symptom too.>

Cause: <mod B> <version> removed/renamed <symbol>. <mod A> <version> still calls it from <call
site>, and the failure is an Error, so its own catch block misses it.

It only triggers if <precondition> — <what the unaffected state looks like>.

<N> fixes, pick one:
1) <smallest change with the least side effects, plus what it costs the pack owner>
2) <version pin / downgrade, plus its downside>
3) <drop-in fix artifact — say explicitly that it needs no changes to the other mods>

Reproduced and fix verified on a real <version> <loader> dedicated server.
```

Rules:

- Rank the workarounds by side effects on the pack owner, not by convenience to you. Say what each one costs them (lost metrics, an older pinned library, an extra dependency).
- Always name the precondition. A bug behind an unset config key looks like "not affected" and sends people down the wrong path.
- Give a one-line variant for tickets or DM titles.
- Do not advertise a fix artifact before it is published; use a placeholder and say the link follows.
