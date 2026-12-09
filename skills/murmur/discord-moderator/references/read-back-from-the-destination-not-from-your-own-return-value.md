<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Read back from the destination, not from your own return value

A `200 {"ok": true}` from your handler proves your handler returned `ok`. It does not
prove the message reached Discord, and it does not prove the row was persisted —
those are two different systems and both can fail while your response says fine.

- **For an outbound effect, `GET` the created object back by id** from the destination
  API and compare its content. Then delete the probe.
- **For a persisted effect, re-`SELECT` the row** and check the count moved by exactly
  one. "7 → 8 rows" is evidence; a 200 is not.
- **Probe the path the way the service sees it.** When a real user reports a 502 but
the journal shows nothing, run `scripts/probe-discord-path.py <channel_id>` — it does
identity → channel fetch → POST → DELETE with the same credential and permissions,
so all-OK isolates the fault to your handler and a failing step names the cause.
Never conclude "it must be Discord" without this.
- **Clean up every probe artifact** — both the Discord message and any database row
  it created. A test message left in a member's ticket is a real defect.

### The owner checks your numbers, so reconcile them before you report

This owner reads the console himself and replies with a screenshot and one line
(`still see 0s?`, `this graph still looks bad`, `??`). Every such round costs a full
cycle, so make the claim survive his check the first time:

- **Reconcile the displayed figure against the datastore**, not against your query's
  return value. If the panel shows 771 and `SELECT COUNT(*)` says 771, it is evidence;
  if you never ran the SELECT, you are guessing.
- **A number that looks wrong may be a correct number shown misleadingly.** 712 real
  samples presented with clock-time labels on a 30-day span read as fabricated. Check
  the presentation axis before assuming the data is broken — and state which one you
  found.
- **"Deployed" and "fixed" are different claims.** A deploy stamp proves a binary
  moved. It does not prove the owner's symptom is gone; state the symptom, the check
  that now passes, and the evidence for it, or report the deploy only.
- **When a fix is rejected, find the mechanism before patching again.** Two rounds on
  the same surface means the first diagnosis was wrong, not that the fix was
  incomplete — the second attempt should start from a measurement, not another edit.
