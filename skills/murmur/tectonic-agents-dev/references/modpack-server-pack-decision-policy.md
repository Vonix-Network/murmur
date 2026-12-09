# Customer-safe modpack and server-pack decision policy

Use this reference whenever a Tecton customer asks the Server Manager to build, download, install, or update a CurseForge or Modrinth Minecraft pack.

## Decision procedure

1. Identify the exact source link, Minecraft version, loader, Java version, and target server.
2. Determine whether the source provides a dedicated server pack. A client pack is not automatically a server pack and must not be uploaded unchanged by assumption.
3. If a dedicated server pack exists, verify its version and dependency expectations. Explain first-boot work: extraction, config generation, dependency checks, world loading, pregeneration, and memory/CPU pressure.
4. If no dedicated server pack exists, explain the manual/operator build path and the same first-boot risks. Ask for the missing source link or target identity only when it cannot be safely retrieved.
5. The current panel contract does not provide remote file-tree read/write, SFTP put/get, automated CurseForge/Modrinth pack mutation, or arbitrary archive unpack. Report these operations as `blocked:effector`; provide the manual/operator handoff instead.
6. Never claim a download, build, upload, install, restart, or successful server-pack receipt without real tool output and read-back evidence.
7. Target confirmation selects scope only. It never authorizes deployment, destructive actions, credential changes, billing, or publishing.

## Runtime binding

The bot binds this policy before untrusted requester text in `agent/bot.py`. The server-manager training packet carries the same policy so specialist instructions and the main loop do not diverge. Tests should assert both the customer-facing wording and the absence of effect authority.
