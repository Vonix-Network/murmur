# Registry-driven catalog generation

Use this reference when a shop, reward pool, or catalog is generated from content already installed in a Minecraft mod. It applies to datapack products, AntOS-like JSON catalogs, server menus, and other offline candidate emitters.

## Procedure

1. **Pin the source and scope.** Record the exact mod JAR hash, Minecraft/loader lane, requested content family, explicit additions, output root, and forbidden effects. Keep the source tree and live server read-only.
2. **Find the authoritative set.** Inspect the creative-tab display generator and related variant-group classes rather than scraping names. Useful read-only probes are:

   ```bash
   javap -classpath <mod.jar> -c -p <creative-tab-class> <variant-group-class> > scratch/creative-tab.javap
   javap -classpath <mod.jar> -c -p <block-class> > scratch/variant-owner.javap
   unzip -p <mod.jar> assets/<modid>/lang/en_us.json > scratch/en_us.json
   ```

   A direct static field may be a registry object, while a collection field may expand through `variants()`, a color list, or a map. Inspect the owning method before calling a field an item ID.
3. **Expand dynamic variants.** Resolve every collection used by the selected tab or explicit scope. Include slabs, stairs, color/material variants, and other generated forms only when the class/registry evidence puts them in scope. Never add every `_slab` or `_stairs` entry merely because its name matches; unrelated families commonly share those suffixes.
4. **Require item-form evidence.** For each candidate ID, check the installed item registry/config and the mod resources for the blockstate, block model, item model, and English language key. Exclude blocks without an item form and write an exclusion record with the exact ID and reason. Do not fabricate a display name from the registry path.
5. **Reconcile examples and corrections.** A brief's example can be valid but outside the base creative tab. Compare it against the requested scope and classify it as base membership, explicit additive membership, or excluded with reason. Preserve later owner corrections as additive requirements; do not let an older generated count become the acceptance target.
6. **Emit from a deterministic generator.** Sort IDs, use stable filenames, write one listing per exact item/block ID, and keep the candidate under scratch. If the local tree has no files of the requested product type, inspect the consuming mod's classes/resources for the expected namespace and schema; do not treat unrelated task/reward JSON as proof of shop layout.
7. **Validate independently.** Parse every JSON and assert required keys, no extras, one-to-one filename/thumbnail/reward identity, exact category/payment/reward quantity/delivery values, unique IDs, registry existence, language coverage, and no missing models. Run the validator after the last generation write and save a machine-readable report containing counts, exclusions, and errors.
8. **Freeze evidence.** Hash the source JAR, generator, validator, and final candidate files or archive. Read back the manifest and representative products. Report `CANDIDATE` until the exact candidate receives the required review; report `EFFECTS=NOT_PERFORMED` when no external write occurred.

## Failure modes

- **Creative-tab-only enumeration undercounts an explicitly expanded scope.** The tab is authoritative for its own membership, not for later owner additions; maintain separate base and additive sets, then validate their union.
- **Name/suffix enumeration over-includes content.** `_slab`, `_stairs`, color names, and display-name keywords are weak selectors; use them only as search aids, never as membership proof.
- **Collection fields masquerade as item IDs.** A registry field that prints like one object can produce many variants at runtime; inspect `variants()`, color constants, or map initialization before validating the set.
- **A valid registry entry may have no usable item form.** Check the item registry and models before emitting a sellable listing; report the exclusion instead of generating an unreachable product.
- **A green generator is not acceptance.** Deterministic JSON validation proves the candidate's structure only; it does not authorize deployment or prove the live AntOS runtime consumes the catalog.