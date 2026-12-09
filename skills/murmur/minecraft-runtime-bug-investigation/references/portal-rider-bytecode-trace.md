# Portal / rider bytecode trace reference

Use this reference when a modded Minecraft portal report involves a mounted entity, a nearby/recently-mounted vehicle, or a player rollback after dimension travel. It also carries the bytecode-only workflow for settling design-intent and state-scoping questions ("is this mechanic supposed to work this way?") where no crash exists to read — see *Settling design-intent claims from bytecode alone* and *Falsify the stated premise before diagnosing*.

## Evidence pattern from the Dragons of Berk 1.0.1 investigation

The inspected artifact was the exact local `dragonsofberk-1.21.1-1.0.1.jar` from the Wings of Berk server pack. Static evidence showed:

- `DragonPortalHandler.onEntityTravelToDimension` handles server-player travel.
- If a player is riding `ADragonBase` and the target dimension differs, the handler cancels normal player travel and delegates to the dragon.
- The handler keeps a last-mounted-dragon association and can create a pending follow when the dragon is in the current level and within `60.0` blocks.
- After a player dimension change, the pending path looks up/transfers the dragon and calls `startRiding` for the player.
- `ADragonBase.changeDimension` copies passengers, marks player passengers during transfer, calls the superclass transfer, then schedules additional work with `MinecraftServer.execute`.
- Deferred work attempts passenger teleport/re-mount; failure schedules recovery with delay `6` and up to `3` attempts.

These observations support a hypothesis about ordering/re-entrancy or an invalid intermediate state. They do **not** prove runtime reproduction or root cause.

## Reusable extraction workflow

1. Hash and preserve the exact JAR; record Minecraft, loader, mod, and pack versions.
2. Inspect `META-INF/neoforge.mods.toml`, `META-INF/MANIFEST.MF`, and license metadata without exposing secrets.
3. List class entries and identify portal/event/entity classes.
4. Run `javap -p -c` on the handler and vehicle/entity classes.
5. Record only source-located facts: event callback, cancellation, transfer owner, state maps, deferred calls, retry constants, return-value checks, and cleanup paths.
6. Compare the control flow with the report, but label the result `code-supported hypothesis` unless a controlled server reproduction and matching logs exist.
7. Before suggesting an upstream fix, test mounted, nearby-unmounted, outside-range, warm/cold chunk, both directions, repeated travel, optimization A/B, and version comparison.

## Settling design-intent claims from bytecode alone

Use when the question is "is this mechanic supposed to work this way?" rather than "what threw?". A jar's own class names and constants are authoritative evidence about intended design and often settle the question with no server access, no live reproduction, and no console.

1. **Hash and pin the exact jar**, then list entries filtered to the relevant subsystem: `zipfile.ZipFile(jar).namelist()` filtered on keywords (`arena`, `instance`, `summon`, `remote`, `teleport`, `dimension`). Class names alone frequently reveal the architecture — a class named `ArenaInstances` with an inner `Instance` and a seat map proves instancing exists; a class named `ArenaSummonBlocker` names the gate you need to read.
2. **Read the string table before the disassembly.** Extract printable ASCII runs of length 5+ from a `.class` (`re.findall(rb'[ -~]{5,}', data)`), then drop entries starting with `java/`, `net/minecraft`, `Lnet`, `Lcom`, or `(`. What remains is field names, config keys, NBT keys, chat messages, and constant identifiers — usually enough to reconstruct the logic. Chat strings in particular are literal copies of in-game text and confirm which code path a player actually hit.
3. **Parse the constant pool for numeric constants.** Declared thresholds are stored as `CONSTANT_Integer`; walking the constant pool yields them in order. Reconcile against the field-name order recovered in step 2 — the Nth field name pairs with the Nth `ConstantValue` integer where assigned. `[2000, 100, 4000, 6000, 60, 20]` against fields `SPACING, RADIUS, MAX_INSTANCES, SEAT_HOLD_TICKS, EMPTY_GRACE_TICKS, ...` reads directly as "arena instances are spaced 2000 blocks apart, 4000 max".
4. **Recover field names by their role, not their values.** HashMap field names reveal the data model cheaply: a map keyed `UUID -> Integer` named `seats` plus a `seatOrClaim` method is per-player seat allocation; a map keyed `Integer -> Integer` named `ACTIVE_FIGHTS` is a *global* fight registry. That last distinction is often the entire bug.
5. **Trace which persistent-data keys the code reads and writes.** NBT key strings (`ArmageddonInstanceId`, `ArmageddonSendHome`, `ArmageddonArenaBossInstance`) show what state is scoped to a player versus global. If the gate you are auditing reads no instance key while the rest of the system writes one, the gate is instance-blind.
6. **Prefer `zipfile` + regex over shelling out to `unzip`/`javap`.** Both are frequently absent on a WSL host, and zipfile/regex needs no install. `javap -p -c` is still the better choice when it *is* available, since it yields real disassembly; treat the string-table route as the always-available fallback, not the first choice.

## Falsify the stated premise before diagnosing

A bug report carries an assumed model of how the system works. When that model is wrong, the diagnosis follows the wrong path and the reporter's own framing becomes the largest source of error.

- **Extract the premise as a testable claim and check it against the artifact.** "The arena is shared" is a claim about instance allocation; an `ArenaInstances` class with per-player seats refutes it. Do this *before* explaining the symptom, not after — a correct symptom explanation built on a false premise still misleads the owner.
- **Say plainly when the reporter's stated model is inverted**, including when the reporter is the owner. An inverted assumption is usually why the report looked unexplainable to them; naming it is the finding, not a contradiction of them.
- **A global gate in a per-instance system is a defect class.** When the subsystem scopes state per player/party but the gate that admits the action consults only global state, players bypass into state that is not theirs. Look for this whenever a report describes "I ended up in someone else's X".
- **Separate the defects you find.** An instance-blind gate and a progression-check bypass are two defects with two causes and two fixes. Report them as distinct findings; do not merge them into one root cause because one incident exposed both.

## Report wording contract

Prefer:

- “Static inspection confirmed …” for bytecode facts.
- “The code path is consistent with …” for symptom alignment.
- “Working hypothesis …” for causality not yet reproduced.
- “Runtime reproduction remains outstanding …” for missing live evidence.
- “Suggested review area …” instead of prescribing an internal rewrite to a maintainer.

Avoid:

- “verified bug” when only bytecode was inspected;
- “C2ME is innocent” without A/B testing;
- claiming the player was mounted when the report only says a dragon was nearby;
- claiming a newer upstream version fixes the issue before testing it;
- distributing modified proprietary mod jars or copied source/assets.

## Shareable report contract

For a report intended for a maintainer or Discord community:

- Use normal Markdown headings, tables, bullets, and fenced code only where useful.
- Do not wrap every paragraph in `>` blockquote syntax. A user explicitly rejected that presentation as visually poor.
- Include an executive summary, environment, reported symptom, inspection method, confirmed facts, hypothesis, focused reproduction matrix, collaboration offer, and evidence limitations.
- Identify Oro as “Vonix’s main agent and developer” when the owner requests that voice.
- Keep separate player reports as separate investigation leads; do not merge unrelated symptoms into one causal claim.
- A self-contained HTML version may be paired with Markdown for sharing. Verify title, headings, HTTP status/content type, security headers, and mobile/desktop rendering before reporting publication success.
