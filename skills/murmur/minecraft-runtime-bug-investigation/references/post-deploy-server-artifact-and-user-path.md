# Post-deploy server artifact and user-path diagnosis

Use this branch when a built or accepted Minecraft server mod is reported as not working after delivery.

## Procedure

1. Pin the exact server identity, Minecraft/loader/Java lane, candidate ID, artifact path, and candidate SHA-256.
2. Inspect the live `/mods` directory through the approved read-only panel route. Search by a distinctive filename stem with an untruncated match result; do not infer absence from an alphabetically truncated listing.
3. Obtain the exact live JAR hash through the approved read-only file or manifest route. Filename, mod metadata, byte count, or modified time alone does not prove artifact identity.
4. Read a fresh boot-log window and require both the loader/version marker and the candidate's own entrypoint/enable marker. `running`, source presence, an accepted candidate, or a prior disposable boot is not live activation proof.
5. Classify before editing:
   - absent or hash-mismatched JAR → `DEPLOYMENT_OR_ARTIFACT_MISMATCH`;
   - exact JAR present but no load marker → loader/discovery or startup failure;
   - exact JAR loaded but user path not exercised → `USER_PATH_NOT_EXERCISED`;
   - exact JAR loaded and user path fails → inspect event wiring, dependency state, and peer-mod compatibility.
6. For tab-list, permission, or metadata features, run separate controls for a player joining/rejoining with the prefix already present and for a prefix/group change while the player remains online. A display-name event proves only the packet-build path; it does not prove an online metadata change causes a refresh.
7. Keep live effects separate. Installing a JAR, restarting, kicking/rejoining players, or changing LuckPerms data requires separate owner authority; diagnosis remains read-only until those effects are authorized.

## Evidence minimum

Record the server ID/name, live JAR filename and SHA-256, boot marker lines, relevant dependency versions, exact player/user-path evidence, and the disposition. Preserve the accepted candidate and its prior disposable evidence; do not relabel a deployment mismatch as a source defect.

## Common pitfalls

- Search by a short filename stem, not a human mod name, because panel matching is filename-based and punctuation/spacing can differ.
- Do not install or restart merely because a candidate passed a disposable runtime; acceptance authorizes neither effect.
- Do not call a reconnect pass proof of live rank-change refresh; the two paths exercise different server events and timing.
