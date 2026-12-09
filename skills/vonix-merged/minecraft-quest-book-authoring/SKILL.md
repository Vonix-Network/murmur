---
name: minecraft-quest-book-authoring
description: Use when authoring a pack's FTB Quests book.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-quest-book-authoring sha256:674f83a1ef0931cb; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft quest-book authoring (FTB Quests)

Use when a pack needs its quest book written, rewritten, extended, or reviewed: act structure, chapter
JSON, task/reward design, prose pass, and the boot gate that proves it loads. Covers FTB Quests on
NeoForge 1.21.x (`ftb-quests 2101.x`), which is the shape the Vonix packs use.

## The one structural rule

**The quest book is code, not a file you edit.** Keep a hand-authored JSON source of truth (one file per
chapter, plus a `_groups.json`), generate SNBT from it, and never hand-edit generated SNBT at scale. A
book of 100+ quests is unmaintainable by hand: dependencies are id references, ids are hex, and a single
missing separator silently kills the chapter with no error in the console.

## Procedure

1. **Index the pack's real ids first.** Never author a task from memory. Walk the mod jars the server
   actually loads and dump every id you can resolve:
   - items/blocks: `assets/<ns>/models/item/*.json`, `assets/<ns>/blockstates/*.json`
   - advancements: `data/<ns>/advancements?/*.json`
   - structures: `data/<ns>/structure/*.nbt`, biomes, dimensions
   - entities: `assets/<ns>/lang/en_us.json` keys starting `entity.<ns>.`
   `minecraft:` ids go in unvalidated (the vanilla registry is not in the mod jars); everything else must
   resolve or the build fails. One pass over ~50 jars yields ~1.3k items and ~900 advancements.
2. **Copy the schema from a chapter that already loads.** Read a shipping chapter in the same pack/loader
   and mirror its field order, tab indentation, `size: 1.2d`-style suffixes, and CRLF line endings. Do not
   invent the shape from memory — a NeoForge 1.21 FTB chapter and a 1.18 one differ.
3. **Generate.** Deterministic ids (`B%02X…%04X` per act/quest, task ids offset from the quest id), one
   separator between every array element, `\r\n` written via `open(..., newline="\r\n")`. Emit
   `chapter_groups.snbt` and `reward_tables/*.snbt` from the same run.
4. **Lint the SNBT with an independent recursive-descent parser** (not the generator's own string logic).
   Required grammar: compound/list, `,` or newline as separator, quoted strings, bare tokens. Prove the
   linter with a control set: every shipping chapter must PASS and a deliberately malformed file must
   FAIL with a line number. Two real generator bugs surfaced only this way — missing element separators
   and doubled `\r\n`.
5. **Install additively, then boot a dedicated server.** Copy the generated chapters into
   `config/ftbquests/quests/`, then assert the FTB log line:
   `Loaded N chapter groups, M chapters, K quests, R reward tables` — and check the arithmetic against the
   previous count. That single line is the acceptance evidence; a chapter that fails to parse is simply
   absent from `M` and `K`.
6. **Only then** wire prose, rewards, images and cross-chapter dependencies.

## Book design the owner actually asks for

- **Act framing, not place framing.** Chapters named after locations read as a task list. Name acts after
  the question each answers, keep one named question per act, and keep the total target explicit
  (8 acts ≈ 300+ quests is a flagship; 42 quests in 4 chapters is a demo).
- **Act 0 "Introducing" ships before Act 1**: whistle/bond mechanics, what death costs, fast travel, food,
  the metal tiers, and the one line that sets expectations — the book says what to do and who wants it
  done, never what to feel.
- **A reference chapter alongside the acts** (one entry per creature/system, observation or item tasks)
  so players can look things up without leaving the book. Reference books other packs ship (tierlists,
  tips, stat explainers) are the same idea.
- **Task-type mix is the quality metric.** Target roughly: 28% kill/defeat, 20% advancement, 18%
  craft/process, 12% observation, 10% structure, 8% dimension, 4% irreversible choice. A book that is 60%
  "collect N of X" is the failure mode even when every quest is valid — measure the mix in the generator
  output and fix it before shipping.
- **Bond/progress beats use real achievements**, not counters, when the pack's mods expose them
  (`<mod>:<species>` advancements), so the book reacts to state instead of trusting the player.
- **Reward tables for finale loot**: weighted entries beat a flat xp number, and they are the mechanism
  the reference packs use. Verify the schema from the jar (see references) before writing it.

## Prose rules

- 2–4 lines per quest, each under 120 characters, one string per line.
- Concrete over abstract: name the object, the hour, the weight. One line of situation, one of cost, at
  most one of somebody's want. If a third line cannot earn itself, keep two.
- Never instruct the player to feel something; characters state what they want, never what the plot is.
- Route the prose pass to the Grok CLI (`grok-cli`) with a frozen-field contract, then prove it with a
  structural diff plus mechanical checks (line count, max length, banned words) before regenerating.
- Keep the pack's own lore bible as the voice source of truth and cite it in the brief; a prose pass
  without it drifts into generic fantasy register.

## Pitfalls

- **An icon is an item id.** `mod:entity_name` fails validation — use the spawn egg or another real item;
  the generator should reject the entity namespace rather than emit it.
- **Backups must live outside the pack tree.** A `_backup-<date>/` directory left inside
  `quests/chapters/` gets packaged into the release, shipping duplicate chapters to every player. Keep
  snapshots in `evidence/` and assert no `_backup` path exists in the built artifact.
- **Read the artifact back, not just the build log.** Unzipping the finished pack is what caught
  first-party jars missing from `overrides/mods/` (an empty list) and duplicated chapter paths. Assert, in
  the artifact: expected jar count, chapter count, reward-table count, no backup dirs, zip integrity.
- **Repeated-count arithmetic is the fastest real check.** `42 + 24 + 30 = 96` matching the server's
  loaded-quest count proves every chapter parsed; a plausible-looking 90 without the arithmetic does not.
- **A gate that never fails proves nothing.** Run the SNBT linter and the boot gate against a known-broken
  input at least once; keep the failing output as the control.
- **Do not build a chapter around meeting a mod's creature where that mod's own data forbids it.** Spawn rules are data and they are hard gates: read `data/<ns>/spawn/*.json` (or the mod's spawn config) for `dimension`, `world_age` and biome-tag conditions before writing a chapter that assumes a rare creature is found in some other dimension. Measured on one creature mod: every species hard-gated `minecraft:overworld`, which makes "the rare dragon opens the next dimension" unwritable as drafted. The fix is usually better design anyway — the creature is *transport into* the chapter, not a reward found inside it, so gate the chapter on arriving mounted.
- **Gate on named capabilities, never on a level number the author has not shipped.** When a mod's own changelog says "level N unlocks X in a future update", there are N-1 levels of real content and a capstone gated on "max level" points at a ceiling that moves under the pack on the next release. Gate on the capabilities that already exist and are named in the lang file (target assist, catch-fall, signature move), which no update can invalidate.
- **Do not duplicate the mod's own manual.** When the core mod already ships an in-game book with per-creature pages, discovery levels and its own advancements, quests point *at* it rather than re-teaching it. Copying the same content into FTB Quests creates two sources of truth that drift apart on every mod update, and the pack's book starts lying first.
- **An encrypted reference book cannot be copied.** Some packs ship `LGQ1:`-style base64 envelopes that are
  ciphertext (not zlib/gzip — check before assuming compression). Match their *structure* (acts, chapters,
  reward tables, reference chapters) from the file inventory and say plainly that the prose was not
  readable, rather than implying a comparison you did not make.

## References

- `references/ftb-quests-snbt-traps.md` — the signed-64-bit id trap and the
  `command`-is-a-reward trap, with the preservation check and the
  parse→mutate→serialize discipline.

A consolidated `ftb-quests-snbt-schema.md` (verified field order for chapters/quests, task-type keys,
reward types, reward-table schema, and the log line to assert) is not present in this tree. Derive the
schema from a shipping chapter in the target pack instead — step 2 of Procedure is the substitute, and it
is the more reliable source anyway because it is the schema that actually loads on this loader.
