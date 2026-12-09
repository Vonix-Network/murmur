# Building a visual telemetry console against a real backend

Use when the ask is a dashboard of *visual* panels — knowledge graph, agent activity, memory, delegation, live telemetry — rather than forms and tables.

The failure mode is a beautiful panel with invented data. Every step below exists to prevent
that, because a fabricated chart is indistinguishable from a real one to the reader and is the
single easiest thing to be caught on.

## 1. Map the data surface before designing a single panel

Do not design from the panel names. Design from what each endpoint actually returns.

```bash
for p in graph memory training skills sessions tools approvals audit lifecycle runtime board; do
  printf '%-12s ' "$p"
  curl -s --max-time 5 "$BASE/api/$p" | python3 -c "
import json,sys
try:
  d=json.load(sys.stdin)
  print('keys:', ','.join([k for k in d][:8]) if isinstance(d,dict) else 'list %d'%len(d))
except Exception: print('ERR')"
done
```

Then read the **values**, not just the keys. A route that returns
`{"entries":[], "entry_cap":60, "scopes":[]}` supports a memory visual *only* once entries
exist; the caps alone support a capacity meter, not a cluster map.

Classify every intended panel before writing markup:

| State | What the panel renders |
|---|---|
| Data present | The real visual, bound to the live fields |
| Route returns empty collection | A designed empty state naming what will appear here |
| Route returns a typed refusal | The server's own reason string, verbatim, in a framed panel |
| No route at all | Nothing. Do not build a frame for it |

## 1b. Count the coverage gap before designing anything

When the ask is "make sure **all** backend features are wired into the UI", measure the gap
instead of trusting a walkthrough of the app. Group the registered routes by their first path
segment to get the real surface area:

```bash
grep -rhoE '\\("(GET|POST)", "/api/[a-z0-9/_+{}.-]+"\\)' src/*.rs \
  | sed -E 's/.*\/api\/([a-z-]+).*/\1/' | sort | uniq -c | sort -rn
```

That yields e.g. *30 feature areas against 8 wired panes* — a number to act on. Then probe
every one for a status code before designing, because a 404 means the route genuinely does
not exist and must not get a frame:

```bash
for ep in $(cat areas.txt); do printf '%-20s ' "$ep"; \
  curl -s -o /dev/null -w '%{http_code}\n' "$BASE/api/$ep"; done
```

Report the table of *area → wired / unwired*, and inside that, *live / refused / empty /
missing*. This is the only honest answer to "is everything wired", and it converts an
open-ended audit into a checklist with a denominator.

## 1c. A pane registry, so a pane cannot be half-added

Adding surfaces one at a time by hand produces markup with no renderer, shortcut keys with
no pane, and panes with no data loader. Make the pane set a single declarative list that
generates the markup, and a separate owner map that says which loader renders which body.

- Generate the `<section class="hud" data-pane="…">` blocks from one table of
  `(id, title)`. A pane that is not in the table does not exist, and one that is gets head,
  body and close control in the same shape as every other.
- Keep an explicit `PANE_OWNER` map of *id → specific loader module*. Opening dispatches
  through that map, so "which file renders this pane" is answerable without grepping.
- **Refresh a delegated pane on every open.** A pane that keeps its first render shows stale
  numbers, and stale numbers are indistinguishable from wrong ones — the operator cannot tell
  a frozen panel from a broken endpoint.

### Navigation does not scale by adding buttons

A deck that grows to one chip per pane is a toolbar, and a toolbar of 24 identical chips is
unusable one-handed. Keep the deck to the handful of surfaces used every minute and put the
rest behind **one grouped launcher** — columns headed by intent (Speech / Model / Runtime /
Agents / Devices), each row the pane name plus its single key. The launcher opens upward
from a bottom deck.

### Single-key shortcuts need a guard that admits every text field

One key per pane is the right contract for this operator, but the "is the user typing"
check is where it breaks: a guard written for `input[type=text]` lets shortcuts fire while
the cursor is in a `type="search"` box, so typing `s` in a search field opens a pane instead
of filtering. Match **any** focused `HTMLInputElement`, `HTMLTextAreaElement`,
`HTMLSelectElement`, or `isContentEditable`, and skip modifiers so chords still belong to
the voice engine.

## 2. A refusal is a feature; a fake chart is a defect

Many backends answer honestly instead of lying. Quote them:

> `"this build has no agent spawn/stop API. The sessions below are real conversations;
presenting them as a controllable fleet would be an invention"`

A panel for agent delegation must therefore render that sentence — not nodes with arrows
between invented agents. The frame is designed so real data can land in it later; the content
at this stage is the refusal.

Make this explicit in the brief and demand a table in the worker's report:

```
panel | endpoint | state (live / empty / refused) | evidence
```

A panel that cannot state its own source is a panel that invented something.

## 3. Seed demo data through the real API, never into the UI layer

When the owner wants to *see what it will look like* populated, the answer is not fixtures
bolted onto the frontend. It is real objects created through the product's own endpoints, so
the demo exercises the same code path a user would.

For a graph: point the graph root at a directory with cross-linking content and let the
server index it.

```bash
# a workspace whose files reference each other gives a real multi-hop graph
cat > README.md <<'EOF'
# Project
Links: [[docs/architecture.md]] [[src/lib.rs]]
EOF
cat > docs/architecture.md <<'EOF'
# Architecture
See [[docs/api.md]] and [[tests/contract.rs]].
EOF
```

For anything write-gated, drive the full loop rather than inserting rows:

1. `POST` the write → confirm it returns a request id and **queues an approval** rather than
   applying immediately
2. `GET` the approval queue → confirm the pending count and the TTL
3. `POST` the decision → confirm `applied`
4. `GET` the collection → confirm the object now exists

That four-step sequence *is* the demo asset: it proves the approval gate works end to end,
which no static chart can show.

**Read the request struct before guessing a field or a vocabulary.** A resolve call that
sends `"choice":"approve"` is refused with `unknown choice; expected 'once' or 'deny'` and
correctly denies rather than silently applying. Grep the server for the `Deserialize` struct
of that route and send exactly those fields — guessing costs a denied batch and a wrong
demo.

## 4. Ship a DEMO-DATA manifest beside any seeded demo

A populated console with no provenance will later be read as real usage. Write the manifest
with the seeded demo as part of the deliverable. It should state:

- every object created, its type and its purpose
- the endpoint and payload used to create it
- that it is synthetic seed data for demonstration
- how to reset to an empty deployment

## 5. Instrument-panel density, not marketing spacing

A console that will be judged as a "system OS" reads as a cockpit: small type, tight gutters,
every region a live instrument.

- Body 12–13px, micro-labels 11px, gutters 8–12px. Generous whitespace reads as a landing page.
- Every panel has a header row: name, one live metric, a state dot.
- Colour encodes state — permission class, freshness, health — never decoration. The same
  class must look the same on every screen.
- **Motion must be tied to data.** A counter that animates on change, a graph that settles, an
  expiry bar that drains at the real TTL rate — all honest. Ambient animation that runs
  regardless of data is a tell that the thing is a mock.
- Consolidate screens aggressively. A flat list of ~19 panels is the failure being corrected;
  6–8 grouped screens with a real information hierarchy is the target.

Reuse only what the owner names as reusable. When they say "the only thing you may reuse is
the voice orb", copy exactly those files into the new tree and write every other module,
stylesheet and shell from scratch — no silent imports from the rejected console.

## 6. Measuring a console you redesigned

Panel text length is a weak proxy and can mislead in both directions. Measure it, but read
the result properly:

- A panel that is byte-identical before and after means the worker never touched it — this is
the honest signal that a "8 files changed" report concentrated in the shell, not the screens.
- A denser panel is not automatically better; a sparse panel may be an honest empty state.
  Do not demand a normalised density table across panels whose data legitimately differs.
- `#console` innerText includes shared chrome, so reading it makes every panel appear to
  begin with the navigation. Probe the panel body element specifically before claiming a
  panel renders nav inside itself.
