<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A gate designed from symptoms does not catch the mechanism

Four "capability exists but never runs" defects looked like one class and were three:
a tool registered against a **null object** (`ClarifyTool::unconfigured()` — every call refuses
while the name is present), a module **exported and never called** (`window.ZeonSessions`), and
an enum with a runner and **no invoker** (`HookEvent`, zero production callers). A gate built on
"every registered tool has a production call site" passes on the first kind, because the
unconfigured sentinel *is* a call site. The gate has to assert the mechanism — "an open session
does not dispatch an unconfigured sentinel" — not the symptom's neighbour.

The same failure appeared in auth: a route whose guard **named the wrong identity** (a bearer
treated as a device, so the owner was refused a per-session grant) is not caught by a gate that
asserts "every route has a guard classification". The route had a guard, correctly applied.

Before proposing or accepting a gate:

- **Name the mechanism in one sentence**, then check the gate would fail on it. If you cannot
  state the sentence, the gate is an inventory of symptoms.
- **Count the mechanisms, not the instances.** Three instances of "broken while present" may be
  three different mechanisms needing three different assertions; one gate that catches the
  specimen is the trap.
- **Mutation-prove it before believing it**, every time: revert the fix, watch the gate go red,
  restore. A gate that passes on the unmodified tree has proven nothing at all. Neutering one
  assignment is usually enough to test a UI-honesty gate; expect several failures, not one.
- **Make sure the gate does not freeze the current structure.** A capability/route/pane-existence
  gate that fails when a route moves into a module or a client leaves `include_str` has encoded
  today's file layout as the release bar. Assert the property, not the path.
