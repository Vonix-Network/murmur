# Modpack Engineering and Release

`applies_to`: Java Edition modpacks distributed through Modrinth, CurseForge, packwiz, or equivalent; verify current format/platform rules.
`source_fetched_utc`: 2026-08-07T02:28:44Z
`primary_sources`: https://docs.modrinth.com/api/operations/createversion/ ; https://packwiz.infra.link/ ; target CurseForge documentation.

## Pack contract

Pin MC patch, loader/version, Java, exact mod file/version IDs and hashes, dependencies, side, configs/defaultconfigs, datapacks/resource packs, scripts, startup requirements, and license/source provenance. Maintain explicit client and dedicated-server manifests; remove or document client-only content.

## Compatibility workflow

Inventory the complete set, normalize IDs/versions, classify loader/MC/Java/side/dependencies, compare changes, and stage one controlled update. Preserve a last-known-good pin set. For a crash, use evidence-ranked binary search rather than broad removal; if file/backup effectors are absent, stop with `blocked:effector`.

## Release

A release candidate needs reproducible artifacts, hashes, changelog, dependency metadata, license review, platform file IDs, loader/MC matrix, server-pack validation, rollback pin, and upload/read-back evidence. Modrinth’s current API requires version metadata and files; do not infer publication from a local archive or API acknowledgement.

Never redistribute an ARR mod or expose provider credentials. Load existing pack comparison, rollback, supply-chain, and release skills for procedure.
