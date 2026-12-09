---
name: agent-zero-operations
description: Install, configure, and safely use Agent Zero.
license: MIT
author: Hermes
version: 0.1.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/agent-zero-operations sha256:c2dc2600145ec690; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Agent Zero operations

This skill guides Hermes through official Agent Zero installation, first-run model setup, host bridging, backups, and bounded daily use. It does not replace the current Agent Zero source for architecture or exact version behavior, and it does not authorize exposing an instance, granting secrets, or running production work. Docker is the default isolation boundary; the host connector is optional and must be installed on the host, not inside the container.

## Project workspace boundary

When Agent Zero is used for Vonix work, create a project-scoped brief that pins one canonical folder and GitHub lineage. Home, Venary, and Social remain separate; do not mount or edit sibling/historical/runtime trees as source. Keep credentials and runtime data out of the project packet.

## When to Use

- The user asks to install, start, or update Agent Zero.
- The user asks to run Agent Zero with Docker or A0 Install.
- The user asks to configure a cloud, account-backed, or local model provider.
- The user asks Agent Zero to access host files through A0 CLI.
- The user asks about projects, memory, skills, plugins, backups, or the Web UI.
- The user asks to expose Agent Zero on a LAN or through an internet tunnel.

## Prerequisites

- Choose one path: A0 Launcher, A0 Install, or direct Docker when Docker is already installed and running.
- For model setup, have the provider account or API key required by the selected provider. Never put credentials in prompts or public files.
- For host-machine files, install A0 CLI on the host computer. Do not run its installer inside the Agent Zero container.
- For local models, run Ollama or LM Studio on the host and make its API reachable from Docker.
- Before LAN or internet access, enable Web UI authentication.
- Source basis: official installation guide, quickstart, usage guide, repository README, and safety model at `https://github.com/agent0ai/agent-zero` and `https://www.agent-zero.ai/p/docs/installation/`.

## How to Run

Use the `terminal` tool for the exact installer or Docker commands in Quick Reference. Use `read_file` for local run logs or saved configuration, and `web_extract` for current official documentation when a version-sensitive detail is missing. Open the printed Web UI URL in a browser, complete onboarding, and report observed state separately from inferred configuration.

## Quick Reference

- macOS/Linux install: `curl -fsSL https://bash.agent-zero.ai | bash`
- Windows PowerShell install: `irm https://ps.agent-zero.ai | iex`
- macOS/Linux Quick Start: `curl -fsSL https://bash.agent-zero.ai | bash -s -- --quick-start --name agent-zero --port 5080`
- Windows Quick Start: `& ([scriptblock]::Create((irm https://ps.agent-zero.ai))) -QuickStart -Name agent-zero -Port 5080`
- Direct Docker: `docker run -p 80:80 -v a0_usr:/a0/usr agent0ai/agent-zero`
- Alternate Docker port: `docker run -p 5080:80 -v a0_usr:/a0/usr agent0ai/agent-zero`
- Host A0 CLI, macOS/Linux: `curl -LsSf https://cli.agent-zero.ai/install.sh | sh`
- Host A0 CLI, Windows PowerShell: `irm https://cli.agent-zero.ai/install.ps1 | iex`
- Start the host connector: `a0`
- Web UI: `http://localhost:<PORT>`
- Ollama host URL from Docker: `http://host.docker.internal:11434`
- Ollama Linux install: `curl -fsSL https://ollama.com/install.sh | sh`
- Ollama model: `ollama pull llama3.2`
- Automated setting key: `A0_SET_{setting_name}={value}`
- Persistent container data: `/a0/usr`
- Backup UI: `Settings -> Backup & Restore`

## Procedure

1. **Choose the boundary.** Use A0 Launcher for a guided desktop setup, A0 Install for terminal, SSH, server, recovery, or scripted setup, and direct Docker only when Docker is already installed and running. Do not treat a source checkout or downloaded image as a running instance.
2. **Install one instance.** Invoke the matching Quick Reference command through the `terminal` tool. For servers or automation, use Quick Start so one instance is created and the installer exits without menus. Use `--skip-runtime-setup` or `-SkipRuntimeSetup` only when Docker must already be working.
3. **Open the Web UI.** Navigate to `http://localhost:<PORT>` or the URL printed by the installer. Complete authentication prompts and onboarding before using the agent.
4. **Configure model roles.** Choose Cloud, AI account, or Local access. Select a main model for conversation and reasoning, and a fast utility model for summaries, naming, and internal work. Configure an embedding model when memory or knowledge indexing needs it.
5. **Connect local models carefully.** For Ollama, pull a model on the host, select Ollama in Agent Zero model settings, and use `http://host.docker.internal:11434` from Docker. Do not use `localhost` or `127.0.0.1` for a host service from inside the container. If the service listens only on loopback, change it to a Docker-reachable address and limit the port to trusted clients.
6. **Add host access only when needed.** Invoke the A0 CLI installer through the `terminal` tool on the host, then run `a0`. Use this bridge for real local files, host terminal execution, or host-browser workflows; keep ordinary work inside the Docker instance.
7. **Use bounded workspaces.** Start with New Chat and a concrete request. Use Projects for isolated files, instructions, secrets, memory, and model presets. Prefer `/a0/usr` or a project workspace for important files, not temporary directories.
8. **Control extensions and memory.** Before installing a plugin, read its description, README, permissions, and source link. Keep active skills short and intentional. Review Memory when behavior is stale or wrong; remove test data and back up before bulk cleanup.
9. **Back up before change.** Open `Settings -> Backup & Restore` and create a backup before major updates, plugin experiments, bulk memory cleanup, moving machines, or reorganizing important project files. Keep credentials separately because secrets may not be included in backup archives.
10. **Expose only deliberately.** Enable authentication before LAN or internet access. For a shared deployment, use the current Sharing guide and verify the actual reachable URL; never infer internet safety from a healthy local Web UI.
11. **Update through the supported path.** Use `Settings UI -> Update tab -> Open Self Update` when the installation offers it. Re-check the Web UI and restore path after the update.

## Pitfalls

- The Web UI being reachable proves only that the service is up; it does not prove that models, authentication, host access, backups, or network policy are correct.
- `localhost` and `127.0.0.1` inside Docker point back to the Agent Zero container, not the host model server.
- A0 CLI is a host connector, not a replacement chat agent. Install and run it on the host.
- Map a host-managed directory to `/a0/usr`; do not map the entire `/a0` directory when upgrading. Create a backup even when volumes are used.
- If port 80 is occupied, use another host port such as `-p 5080:80` and open the matching local URL.
- Saved `settings.json` values take precedence over `A0_SET_` defaults; restart the container or process after changing environment variables.
- Official pages can show different launcher release links as the project evolves. Prefer the current official installation or Launcher page over copying an old versioned download URL.
- Treat plugins as code. Do not install one solely because it appears in the Plugin Hub.
- Stale or incorrect memory can steer later processing. Inspect, edit, or delete it rather than assuming the model is malfunctioning.
- Never expose an unauthenticated instance to the internet, mount an entire home directory, or grant remote execution on an untrusted machine.

## Verification

Open `http://localhost:<PORT>`, confirm the Agent Zero welcome screen or dashboard loads, complete onboarding, and send one concrete request; accept the setup only when the request produces an observed response and the chosen model/authentication state is recorded.
