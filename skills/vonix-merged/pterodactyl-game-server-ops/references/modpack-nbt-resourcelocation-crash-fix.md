# Modpack structure-NBT ResourceLocation crash + fix

## When this fires

A staged local boot test (see `staged-local-boot-test-before-modpack-swap.md`)
crashes **during fresh worldgen** — AFTER all mods load (KubeJS ran, LuckPerms
started), while generating brand-new chunks. The root cause in the crash report
is a `ResourceLocationException`, e.g.:

```
Caused by: net.minecraft.ReportedException: Feature placement
Caused by: net.minecraft.ResourceLocationException:
  Non [a-z0-9/._-] character in path of location: epic:chests/DungeonPoop1
    at ...RandomizableContainerBlockEntity.m_59631_(...)   # baked LootTable tag
    at ...StructureTemplate.m_230328_(...)                 # placing a structure
    at ...ChunkGenerator...                                # during chunk gen
```

Key traits:
- The bad string is a **hardcoded resource id baked into a structure's chest
  block-entity `LootTable` NBT tag** (uppercase / illegal chars). The actual
  loot-table FILE in the jar is usually correctly lowercase — only the NBT
  reference is wrong. Vanilla `ResourceLocation` rejects uppercase, so it
  crashes the moment that structure tries to place.
- It is a **pack-content bug shipped by the mod/pack author**, NOT caused by
  your Vonix mod injection. Confirm this: the crash report's mod list shows
  every Vonix mod `DONE`, and the failing frames name a content mod
  (structure/dungeon mod), never `vonix*`/`luckperms`/`viscord`.
- It is a **regression** when the pack update bumped that mod's version
  (worked example: Linggango 6.5.2→6.5.3 bumped Epic Dungeons 1.2.0→1.2.2;
  1.2.2 introduced the bad NBTs). Prod's existing world doesn't crash until a
  player explores into UNGENERATED terrain where that structure spawns — so
  the site boots fine and then crashes hours later. Treat as a hard ABORT
  condition, not "ship and watch".

## Why the staged boot test catches it and prod-state hides it

Local boot generates a fresh throwaway world → immediately hits the structure
→ crashes. Prod keeps its existing world → boots clean → time-bomb. This is the
whole reason the "boot a fresh world locally before swapping prod" discipline
exists. Do not skip it for operator-supplied packs.

## The fix (length-changing NBT string replacement — needs a real NBT parser)

The bad refs live in **gzipped `.nbt`** files, so plaintext grep/sed won't find
them and a naive byte-swap corrupts the file (NBT strings are length-prefixed;
`DungeonPoop1`=12 chars vs `dungeon_poop1`=13 changes the 2-byte length prefix).
Use `nbtlib`:

```bash
python3 -m venv /root/staging/nbtvenv && . /root/staging/nbtvenv/bin/activate
pip install nbtlib          # 2.0.4 verified
```

1. **Enumerate the bad refs** across all structure NBTs (decompress + strings):
   ```bash
   for f in $(find <extracted-jar> -name '*.nbt'); do
     zcat "$f" 2>/dev/null | strings | grep -oE 'epic:chests/[A-Za-z0-9_/]*'
   done | sort | uniq -c
   ```
   Map each bad uppercase ref to the correct lowercase file that actually
   exists in `data/<ns>/loot_table(s)/...` (confirm the target exists before
   mapping — don't invent a lowercase name).

2. **Patch every `.nbt`** with a recursive Compound/List walk (see
   `scripts/patch_modpack_nbt_resloc.py`). `nbtlib.load()` auto-detects gzip
   and `.save()` re-writes preserving gzip + byte order.

3. **Repackage the jar** preserving entry structure. This kind of datapack-mod
   often has **no `META-INF/MANIFEST.MF`** — that's fine, don't fail on it:
   ```bash
   cd <extracted>; NEW=/root/staging/<mod>-vonixfix.jar; rm -f "$NEW"
   zip -q -r -X "$NEW" META-INF/MANIFEST.MF 2>/dev/null   # harmless "Nothing to do" if absent
   zip -q -r -X "$NEW" . -x 'META-INF/MANIFEST.MF'
   unzip -t "$NEW" >/dev/null && echo ZIP_OK
   ```

4. **Verify parity + fix landed**:
   - entry count new == orig (`unzip -l ... | tail -1`)
   - `mods.toml` still identifies the mod (`unzip -p "$NEW" META-INF/mods.toml | grep modId`)
   - zero uppercase refs remain (re-run the enumerate command → empty)
   - spot-check one patched NBT via `unzip -p "$NEW" <path.nbt> | zcat | strings | grep -i <token>`

5. **Swap the fixed jar into the staged pack, re-run the boot test to `Done (`**
   with 0 FATAL / 0 `ResourceLocationException` before deploying. Then deploy.

## Durability note

This is a LOCAL patch to the deployed jar. If the pack author later ships a
new version that still carries the bad NBTs, it must be re-patched — the
`scripts/patch_modpack_nbt_resloc.py` probe is re-runnable with a new FIX map.
Consider reporting the bad-case loot-table refs upstream to the pack/mod dev.

Worked example: Linggango V6.5.3 (2026-07-10), Epic Dungeons 1.2.2, 108 refs
across 21 structure NBTs (`epic:chests/Dungeon{Poop1,Poop2,Random,Sand,Zombie}`
→ `dungeon_{poop1,poop2,random,sand,zombie}`).
