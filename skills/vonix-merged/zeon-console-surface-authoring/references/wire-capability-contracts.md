# Wire capabilities the model invokes: the four contract layers

Applies to any capability that spans a tool description, a tool schema, a server validator and
a client trigger — a render kind, an action verb, a panel id, a settings key. Every rule here
was measured on a capability that was fully built, unit-tested on both sides, green, and
unreachable.

## Enumerate all four before calling it built

```
tool DESCRIPTION    what the model reads, and therefore what it sends
tool schema enum    render_kind: ["chart", …, "nav"]
server validator    the enum variant + the string→type parser + the validator arm
client trigger      panel_id.startsWith('nav-')
```

Measured failure: the client triggered on `nav.` while the server validated `panel_id` against
`[A-Za-z0-9_-]` and refused a dot; no render kind existed on the wire; the schema enum did not
list one. The model claimed its spec was a `table`, was refused as a shape mismatch, and told
the operator it had no such tool. Both unit suites were green — the client suite called the
handler directly, the server suite tested its own validator, and neither crossed the wire.

- **The character class is the security boundary; the client adapts, never the reverse.**
  Widening a server-side id class to fit a client separator turns a bounded identifier into
  something that can reach a path or a selector. Change the client's separator.
- **Adding an enum variant is a workspace-wide edit.** `cargo check --workspace --all-targets`
  names every non-exhaustive `match`; a `-p <crate>` check compiles the definition and hides the
  consumers, so the variant looks done while another crate still fails to build.
- **A variant is also a wire name.** Assert `Nav.kind() == "nav"` and that it collides with no
  drawing kind's name: the client dispatches on that string, so a duplicate routes navigation
  into a renderer.

## The description is the layer that goes stale, in both directions

It was broken twice on the same feature:

- It named an enum value that did not exist (`render_kind: table` for a nav request), so the
  model sent a shape the new code correctly refused. **The code was right and the product was
  broken**, because the model obeys the description, not the implementation.
- It then claimed the request had taken effect. `rendered as nav` means *emitted*; the model
  relayed it to the operator as "the panel is open" for a pane that never opened.

When adding a wire capability, edit the description in the same change and re-read it as the
model would: does it name a literal the validator accepts, does it forbid the near-miss the old
wording invited, and does its success wording match what the tool can actually observe.

- **A tool's success message must not claim an effect it cannot observe.** A tool that returns
  as soon as an event is emitted means *queued*, not *applied* — say exactly that in the
  description, or the model relays the effect to the operator as done.

## Design the refusal, it is the feature

- **A refusal that lists what exists beats one that names the error.** "Refused — mounted panes:
  a, b, c" lets the model retry correctly; "invalid panel" is a dead end.
- **A bare list is only half a refusal.** It answers "what exists", not "which one did the
  operator mean", so the agent guesses — and guesses wrong. Measured: the operator said "open
  setup"; no pane has that id (it is keyed `settings`, merely *titled* "Setup"). The refusal
  listed 26 ids, the model picked `approvals`, and reported success. A real pane opened, not the
  requested one, and the transcript read as though the request was carried out. Before shipping
  a refusal, ask whether the caller could act on it without another guess.
- **Resolve the word the operator used, in the layer that knows what is mounted.** Exact id
  first, then an explicit synonym table, then a one-edit near miss **only when exactly one
  mounted id is plausible**. Ambiguity is refused: opening the wrong panel is worse than saying
  "I do not know that name". An alias whose target is not mounted must fail closed, never fall
  through to a neighbour.
- **A redirect must name both words.** `Pane "settings" (you asked for "setup") is open` — a
  silent redirect is the same defect one layer down, because the operator still has to check the
  screen to learn what happened. Report the resolution (`matched: setup -> settings`) in the
  verdict, not only the pane that opened.
- **Tell the model to pass the operator's word through, not to translate it.** A model that
  helpfully maps "setup" to an id it guessed is guessing at the exact thing the resolver exists
  to decide. Instruct: send the word as said, retry once from the mounted list, and if the
  operator asked for something absent, report it missing — never open a different surface and
  call it done.

## Prove it from the model's side, then from the browser's

- **When a capability is claimed present, drive it from the model's side.** A grep proving the
  handler exists and a test calling it directly both pass against an unreachable feature. The
  proof is one real turn whose tool call succeeds *and* one real browser whose state changed.
- **Bind the capability per turn, not at startup, when its target is session-scoped.** A
  per-session bridge that early-returns on a missing account/session leaves the tool absent from
  the registry with no error anywhere. Verify by asking the model to list its tools in a real
  turn — `/api/tools` is built with `session: None` and legitimately omits per-session tools, so
  its absence there is not evidence of a bug in either direction.
- **A decorator on a published export does not intercept internal call sites.** See the
  "decorator" subsection in SKILL.md — the live handler must resolve the published entry at
  call time.
