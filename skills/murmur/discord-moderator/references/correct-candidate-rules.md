<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Correct candidate rules

1. Use stable `mc_servers.id` values as the join key.
2. Build explicit semantic mappings before additions:
   - `Wings Of Berk` ↔ `Wings of Berk`
   - `OtherWorld [DND]` ↔ `Otherworld [Dungeons & Dragons]`
   - `Stone Block 4` ↔ `FTB StoneBlock 4`
   - `Linggango` ↔ `Linggango`
3. Append only truly absent ticket entries. In the verified run, the final ticket count was 11: eight original entries plus three missing current servers (`Better Minecraft 6`, `How To Train Your Dragon`, `Guns Magic And Dragons`).
4. Preserve all original role-option tuples and append missing proven role mappings at the end. The verified run ended with 13 role options and the newly added HTTYD role at `sort_order=12`; existing options retained their original order.
5. If a candidate has already been applied and is rejected, do not append another correction on top. Re-export or restore the pre-change state, capture a new rollback artifact, and rebuild from that baseline.
