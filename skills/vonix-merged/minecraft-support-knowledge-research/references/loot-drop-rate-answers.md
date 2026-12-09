# Answering drop-rate / "how do I get X" questions from loot tables

When a player asks **"which mob/dragon has the highest drop rate for item X"** or
**"how do I get X"**, and the item/recipe index shows X is *not craftable*, the
answer lives in the mod's **loot tables inside the live jar** — not the wiki, not
the FAQ. Do not deflect to a ticket before checking the jars. (Isle-of-Berk
"dragon blood when brushed" was answerable this way after Nyx had already
deflected — the data was in the jars all along.)

## Where loot tables live in a jar

```
data/<modid>/loot_tables/drops/<mob>_loot.json      # per-mob drop pools (Archipelago Additions style)
data/<modid>/loot_tables/entities/<mob>.json        # vanilla-style entity drops (isleofberk style)
```

Find every table that yields a given item:
```bash
# extract only loot tables, then grep contents (filename usually does NOT contain the item)
mkdir -p /tmp/loot && cd /tmp/loot
unzip -oq "$MODJAR" 'data/*/loot_tables/*' 2>/dev/null
grep -rl "dragon_blood_bottle" */... 2>/dev/null   # lists every table dropping it
```

## Reading a loot pool correctly (the key gotcha)

Each pool entry has `weight`, `functions[].set_count` (the quantity, may be
`{"min":x,"max":y}`), and optional `conditions[]`. The condition is what
distinguishes HOW the drop is obtained:

- `"condition": "minecraft:killed_by_player"` → drops on **kill only**.
- **No condition** → drops **passively / without a kill** (e.g. the one dragon
  that gives blood unconditionally). For HTTYD, brushing a *tamed dragon you own*
  with the **Dragon Brush** (`archipelagoadditions:dragon_brush`, RIGHT-click,
  per-dragon cooldown, ownership-gated) harvests from these same pools without
  killing.

**Weight vs quantity — the single most important nuance.** If every entry that
yields the item has `weight: 1` (a single-entry pool = guaranteed roll), there is
**no rarer/commoner "chance" difference** between mobs. "Highest drop rate" then
resolves to **highest quantity** (`set_count` max). Say this explicitly instead
of inventing probability tiers — never fabricate drop percentages.

## Analysis recipe

1. Extract `loot_tables/*` from the relevant jar(s).
2. `grep -rl "<registry_item>"` to enumerate source tables.
3. Parse each matching entry: mob name (from filename), `set_count` min/max,
   `weight`, and whether `killed_by_player` is present.
4. Sort by count-max desc; the top of that list is the "best source".
5. Cross-check the mechanic: is there a brush/groom/shear tool item + advancement
   + lang string (`tooltip.*` "RIGHT Click on a Dragon to groom them", cooldown
   message)? That confirms the non-lethal harvest path.

## Then seed it (so Nyx answers next time)

Seed BOTH a `velt_faq_entries` row (direct Q&A) and a `velt_wiki_articles`
article (full per-mob yield table). Verify via FTS, export the LLM wiki. See
`seeding-ratelimit-notes.md` for the schema/quoting gotchas.
