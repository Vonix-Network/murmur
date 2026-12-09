# Vonix Guardian on CurseForge

- Project id **1672865** (verify, never assume: `curl -s https://api.cfwidget.com/1672865` and read the title).
- Release uploads must pass **`game_version_names`**, not ids. Ids are rejected with
  `1009 "Invalid game version ID: <id> belongs to an invalid dependency"` even for valid ids.
- Names format for a cell: `["1.18.2", "Forge", "Java 17", "Server"]`, swapping the loader string per cell
  and the Java version per Minecraft line.
- One CurseForge file per (Minecraft version, loader) cell — thirteen files for a full 13-cell line.
- The local `curseforge-mcp` validator (`C:\Users\Pargon\mcp-source\curseforge-mcp\server.py`) regex-matches
  jar names before upload. When a new cell naming appears (e.g. a 26.x line), widen `GUARDIAN_JAR_NAME_RE`
  and then kill the stray `python.exe .../server.py` process so Hermes respawns it — a stale process keeps
  using the old validator and silently refuses the batch.
- Auto-release uploads are fine; `manual_release=true` holds a file as a draft (used when one cell still
  needs a boot gate).
