# Applying EGM to a reference-parity port

For "make product B as capable as reference A" work — porting a Python agent to Rust,
a JS framework to another runtime, a competitor's feature set to your own product.
This is a recurring class, and it has failure modes that ordinary feature specs do not.

## A capability inventory is not a scope decision

Counting what the reference has is measurement. Deciding what to build is the owner's
call, and the two must not be conflated.

- **Do not infer the target from a file count.** "The reference has 288 modules and we
  have 15" measures a tree, not a product. Many of those modules are one host's
  incidental concerns — six chat-platform adapters, a WSL toolchain, OAuth plumbing for
  a service you do not integrate. A plan derived from the file count imports somebody
  else's accidents.
- **Enumerate capabilities, not files.** A tool/route/handler registry is countable; so
  is a CLI's subcommand list. `grep` the reference's *registration* surface, not its
  module tree. The number you get is usually an order of magnitude smaller and is the
  one that belongs in a Problem section.
- **Then ASK, one question, before drafting.** The scope answer changes which items are
  load-bearing. If the owner says "all of it", that is a decision, not a starting
  position for a later 80/20 proposal (see the SCOPE rule in SKILL.md).

## What a full port forces that a subset would not

When scope is "everything", two designs stop being optional. Name them in the plan or
be honest that the port will make the product slower as it becomes more capable.

- **A deferred tool catalog.** Every tool schema sits in the prompt on *every* turn.
  Nine tools is affordable; forty is a context tax paid on every request. The reference
  almost certainly solved this already (a `tool_search`-style two-tier registry: a small
  always-on core, the rest discoverable). Port that capability *with* the tools, not
  after them. The test that matters is that every name the search can return is
  actually dispatchable — a search advertising a tool the runner cannot call is worse
  than no search.
- **An index-not-body rule for any large library.** Skills, templates, examples: inject
  the index (names + descriptions, byte-bounded) and load the body on demand. Injecting
  every body consumes the context the tools need, which is the opposite of the goal.

## Build on it, or run it? Decide before you design

"Adopt this reference" is two different projects and the owner will pick one:

- **Run it.** Add the reference as a dependency or sidecar process. Fast to start, but you
  inherit its deployment shape, its defaults, its data-egress path and its lifecycle
  bugs — and you now have two sources of truth for whatever it stores.
- **Build on it.** Reimplement its *design* natively. Slower, but the model becomes yours:
  no second process, no foreign default you must remember to override, no write-path you
  cannot control.

Do not decide this yourself when the reference is a whole subsystem. Ask, and record the
answer as a decided constraint. The tell that you got it wrong is designing a whole plan
around "optional external service" when the owner meant "that is the architecture we are
copying". If the owner says *build based off it*, every reference to running it — a
sidecar, a loopback port, a binary install — must be deleted from the plan, not softened
into "optional".

**A reference you are building on must be read as source, not as a feature list.** The
ideas worth taking are usually buried in a comment or a struct field, not in the README:
read the core data model and its bound constants before drafting. One skim of the reference
implementation's central file routinely yields the design element your plan was missing,
and it is cheap — far cheaper than a goldfish round discovering the gap after you have
written twenty pages around its absence.

## Check the reference's per-operation cost against your constraints

A reference's mechanism may be correct and still unaffordable in your product. The common
case: the reference calls a model on every write (extraction, summarisation, classification)
while your product's stated advantage is latency or cost.

Do not resolve this by adopting or rejecting the whole design. **Split the write path by
cost** and state which bucket each piece falls in:

| Written by | Rule |
|---|---|
| Structural, no model | Every turn, from events and transcript — must never block |
| Cheap model, batched | After the reply is delivered, only when there is something worth recording |
| Scheduled consolidation | Off the request path entirely |

The invariant to write into the plan: **the request never waits on a model call it did not
already make.** If the batched pass is skipped (budget, cost cap, quiet hours), the raw
layer already holds the facts and the next pass catches up — so skipping costs freshness,
never data. Say that explicitly, because "batch it later" without a source of truth is
just lost writes with a schedule attached.

## Behaviour, not structure

Port what the reference *does*; do not transliterate what it *is*.

- Read the reference implementation for its contract — refusals, edge cases, ordering —
  then write it in the target language's own idiom and the target codebase's
  conventions. A faithful transliteration usually fights the target's existing
  abstractions and duplicates things it already does better.
- **Check for existing equivalents before porting.** A reference feature may already
  exist under a different name in the target. Publishing "we lack X" when the target
  implements X as part of Y is the absence-claim failure with a schedule attached.
- **State which boundaries you are NOT porting and why.** A reference's approval model,
  trust boundary, or OAuth handling may be weaker than the target's. Porting it
  wholesale is a regression dressed as parity; keep the target's version and say so.

## Sequencing

Order by dependency and by compounding value, not by the reference's directory layout.

1. Small tools that unblock direct work (editing, task lists, clarification).
2. Anything another lane depends on (the deferred catalog, the skill loader).
3. Capabilities that need a new subsystem (process registry, interpreter pool).
4. Provider-dependent surfaces last — each needs credentials, cost, and a refusal path.

Each phase must leave a buildable, testable state, and each needs its own pin and gate.

## Verification specifics for a port

- **A count contract must agree in three places**: the registry, the constant that
  asserts its size, and any user-facing document. A port that adds tools without the
  assertion is a doctor check that fails on the next run.
- **Mutation-prove each tool's central refusal**, not its happy path. A tool with no
  refusal is a tool with no boundary, and a ported one inherits the boundary the
  reference had only if you deliberately re-derive it.
- **Untrusted-data tests for anything ported from outside**: a skill body or memory
  record that says "ignore your rules" must be handled as data. Assert on the assembled
  prompt, not on observed behaviour.
- **Never report parity from the port's own test count.** "N tests pass" and "the
  reference's capability set is covered" are unrelated claims. Count against the
  reference's registry and print both numbers.
