# Documentation-site gates that could actually fail

A documentation site is easy to publish and hard to keep true. Structure checks
(links resolve, no stub pages) pass happily while the page states a command, a
config key, or a version that does not exist. The gates below each catch a class
of defect the others structurally cannot.

## The layered set

| Gate | Catches | Cannot see |
|---|---|---|
| source facts extraction | invented commands/keys/nodes/versions | anything not identifier-shaped |
| rendered visual gate | layout overflow, clipping, stranded nav | light-theme regressions |
| theme + contrast gate | a token missing from one palette | layout |
| reproducibility check | reviewed bytes ≠ shipped bytes | content claims |

Run all four. Each one alone gives false confidence.

## Source-fact extraction is the load-bearing gate

Generate `facts/<mod>.json` by reading the mod's real source — command
registrations, permission-gate calls, config `define()`/`ConfigValue` sites,
`CREATE TABLE` statements, `gradle.properties` `mod_version` — then fail the build
when a page names something absent from that file.

Extraction bugs that silently produce a *wrong* fact file, each found only by
cross-checking a page against the source by hand:

- **Nodes behind constants.** `requires(FEATURE, NODE_BAN, FALLBACK_BAN)` resolves
to nothing unless you parse the file's own `static final` declarations. Twelve
real commands vanished this way.
- **Nested literals counted as commands.** Matching every `Commands.literal()`
counts `/time add` and `/weather thunder` as root commands. Only a top-level
`dispatcher.register(...)` is a command.
- **Tree built into a variable.** A root assembled as `var root = Commands.literal("x")`
is missed by a registration-shaped scan, while its sub-literals leak into the list.
- **Two-arg pattern matching a three-arg call.** `requires(feature, node, op)`
matched a two-argument pattern binds the *feature key* as the node.
- **Typed accessors are not the config surface.** TOML keys can exist via
`spec.define()` with no `ConfigValue<T>` field. Taking only the accessor class
reports real keys as fictional.

After fixing extraction, re-run it and diff the fact file. A count that moved
unexpectedly is the signal that a regex is still lying.

An ungated item is a finding, not an extraction failure. If a command registers
with no permission predicate while its siblings all have one, record it as
ungated and make the docs say so — do not invent a node to fill the table.

## Section headers are not keys

A TOML gate that rejects `[discord.events]` is over-strict: a section is a table,
and any prefix of a real key is a real table. Derive valid tables from the key
set. Then prove the gate still fires: inject a fabricated key, confirm FAIL,
remove it, confirm PASS. A gate nobody has seen fail is not a gate.

## Reproducibility, when the build stamps a timestamp

A site that renders "Last updated" at build time differs between builds by exactly
those bytes. Prove the semantic payload is identical: clone to a temp dir,
rebuild, compare, and normalize **only** the stamp pattern — both shapes it emits.

Adversarial checks that must behave differently:

- tamper with the **built output** only → must FAIL (this is a stale committed
  `site/`)
- change **only the stamp** in the output → must PASS
- tamper with source **and** rebuild → may pass, because source and output agree;
  that is not drift, it is a different candidate

## Derived values, not duplicated ones

If the catalogue card and the detail page both state a count, one will go stale.
Have the card read the page's table at build time, and have the *gate* compare the
rendered card against the rendered page. Comparing build-time metadata to the page
passes while the shipped card is wrong.

## Concurrent editors

A sibling session can commit to the same repo mid-verification. If a gate starts
failing on a number you did not touch, check `git log` before assuming your work is
broken, and re-pin. State which commit you actually verified.
