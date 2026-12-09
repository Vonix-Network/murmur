# SKILLS-INVENTORY — Hermes × ZeroClaw merged skill library

Phase 0+1 deliverable of the SKILLS-MERGE BRIEF v0.1 (dispatch 2026-12-09).
Generated programmatically from the live source trees; every row carries the
source path and content hash recorded at inventory time.

## 1. Source libraries (raw enumeration)

| Library | Root | SKILL.md count | Status in merge |
|---|---|---|---|
| hermes-oro | `/home/vibegonex/.hermes/profiles/oro/skills` | 456 (118 in `.archive/`) | 338 live skills = primary Hermes source |
| hermes-default | `/home/vibegonex/.hermes/skills` | 62 (1 in `.archive/`) | 23 default-only skills add coverage; 38 names superseded by oro |
| zeroclaw-registry | `github.com/zeroclaw-labs/zeroclaw-skills` (cloned, pinned at inventory hash) | 19 | all carried |
| zeroclaw-builtin | `crates/zeroclaw-runtime/src/skills/assets/zeroclaw-docs` (embedded in binary) | 1 | stays builtin — never shadowed by a bundle skill |

**Raw total enumerated: 538 SKILL.md files.**

## 2. Dedupe policy (applied before clustering)

1. **`.archive/` exclusions:** retired copies are excluded from the merge
   (118 in oro, 1 in default). They remain recorded in the raw TSV.
2. **Same name in both Hermes roots:** the oro profile is the live library
   Oro runs with, so oro wins. Recorded:
   - 16 byte-identical pairs (carried once): architecture-diagram, ascii-video, box, competitor-news-monitor, document-to-action-items, docx, email-inbox-triage, inspecting-hermes-desktop-dom, meeting-action-items, microsoft-office, obsidian, pdf, requesting-code-review, sdlc-review, weekly-review-planning, xlsx
   - 22 divergent pairs (oro version used, default variant noted): blocked-page-recovery, claude-code, claude-design, codebase-inspection, codex, computer-use, dogfood, github, google-workspace, grounded-citations, hermes-agent, hermes-agent-skill-authoring, humanizer, llm-wiki, opencode, p5js, popular-web-designs, powerpoint, product-price-monitor, systematic-debugging, test-driven-development, xurl
3. **Default-only skills** (23): carried as additional coverage.
4. **ZeroClaw builtin** (`zeroclaw-docs`): embedded in the runtime binary; it is
   NOT reproduced in the bundle (a bundle skill of the same name would shadow
   the builtin). Its content participates in cluster decisions as a source
   reference only.

## 3. Canonical source set

| Canonical set | Count |
|---|---|
| Hermes (oro live + default-only) | 361 |
| ZeroClaw (registry + builtin reference) | 20 |
| **Total canonical sources** | **381** |

## 4. Cluster map (Phase 1 — Luna-approved, APPROVED_WITH_EDITS)

Luna verdict (GPT 5.6 Luna, Codex CLI, read-only, xhigh, 2026-12-09):
`APPROVED_WITH_EDITS`, consistency check PASS. Applied edits: OC1 output renamed
`code-reviewer`; OC2 output renamed `zeroclaw-simplify-review`; OC4 absorbed
`github-pr-workflow` and its `github` member uses the oro-live version of the
divergent pair; OC5 absorbed `parallel-cli`; OC8 swapped `discord-management`
for `venary-discord-bot` (explicit automod/moderation coverage); OC13 absorbed
`kanban-orchestrator`; OC7 (discord-community-support × public-support-bot-ops)
DROPped — Luna found the jobs only superficially alike (project Q&A/issue
drafting vs public support-bot operations), so both skills carry over unmerged.
Luna also verified Luna-side that the 30 same-library duplicate (library,name)
rows in the raw TSV are all `.archive`-vs-live pairs, already excluded by §2.1.

Legend: (a) Hermes-only carry, (b) ZeroClaw-only carry, (c) overlapping —
merged, (d) conflicting — quoted verbatim into SKILLS-CONFLICTS.md for
Pargon. `zeroclaw-docs` is the embedded builtin: cluster-adjacent but kept
builtin (see §2.4).

### (c) Overlapping clusters — merge targets (approved)

| Cluster | Output skill | ZeroClaw source | Hermes sources (verbatim content) | Rationale |
|---|---|---|---|---|
| OC1 | code-reviewer | code-reviewer | github-code-review, requesting-code-review | same job: structured code review |
| OC2 | zeroclaw-simplify-review | zeroclaw-simplify-review | simplify-code (default-only) | same job: simplification review |
| OC3 | auto-coder | auto-coder | autonomous-coding-workflows | same job: autonomous coding loop |
| OC4 | git-assistant | git-assistant | github (oro-live), github-repo-management, github-pr-workflow | same job: git/repo/PR workflow |
| OC5 | web-researcher | web-researcher | grounded-citations, parallel-cli | same job: source-grounded web research |
| OC6 | doc-writer | doc-writer | project-documentation, technical-documentation-writing | same job: documentation authoring |
| OC8 | discord-moderator | discord-moderator | venary-discord-bot | same job: Discord bot management/moderation |
| OC9 | email-responder | email-responder, inboxapi | email-inbox-triage | same job: inbox triage/response |
| OC10 | data-analyst | data-analyst | xlsx (byte-identical pair, carried once), jupyter-live-kernel | same job: data analysis workflows |
| OC11 | sql-executor | sql-executor | postgres-db-operations | same job: SQL/database operations |
| OC12 | knowledge-base | knowledge-base | llm-wiki, support-agent-knowledge-base-training | same job: knowledge corpus build/query |
| OC13 | multi-agent-router | multi-agent-router | agent-delegation, kanban-orchestrator | same job: routing work to agents |
| OC14 | self-improving-agent | self-improving-agent | self-maintaining-saas-agents | same job: self-maintaining agent loops |
| OC15 | x-twitter-scraper | x-twitter-scraper | xurl | same job: X/Twitter content ops |

OC7 was dissolved by Luna review (no merge): `discord-community-support` and
`public-support-bot-ops` join the carry sets.

### (b) ZeroClaw-only carries

| Skill | Note |
|---|---|
| api-tester | Automated API testing with schema validation and load testing. Test REST and GraphQL APIs by sending requests, validatin |
| slack-connector | Full Slack integration with slash commands, threads, and file sharing. Interacts with Slack workspaces on behalf of the  |
| telegram-assistant | Full-featured Telegram bot skill with inline queries and media support. Communicates with users through the Telegram Bot |
| zeroclaw-docs | embedded builtin; not bundled (§2.4) |

### (a) Hermes-only carries

All 361 canonical Hermes skills not consumed by an (c) cluster are
carried verbatim with format conversion only (frontmatter normalised to the
ZeroClaw Agent-Skills contract: `name`, `description` required; `license`,
`author`, `version`, `category`, `tags` preserved where present). Bodies,
sections, and references are byte-identical to source. Provenance is added
as an HTML comment directly under the frontmatter.

## 5. Full inventory — canonical Hermes skills

| Name | Category | Bytes | One-line purpose |
|---|---|---|---|
| apple-notes | apple | 2394 | Manage Apple Notes via memo CLI: create, search, edit. |
| apple-reminders | apple | 3606 | Apple Reminders via remindctl: add, list, complete. |
| findmy | apple | 3823 | Track Apple devices/AirTags via FindMy.app on macOS. |
| imessage | apple | 2442 | Send and receive iMessages/SMS via the imsg CLI on macOS. |
| macos-computer-use | apple | 7342 | Drive the macOS desktop in the background — screenshots, mouse, keyboard, scroll, drag — without stealing the user's cursor, keyboard focus, or Space. Works with any tool-capable m |
| agent-delegation | autonomous-ai-agents | 90974 | Use when delegating work or designing agent workflows. Build bounded candidate packets, preserve role separation, and verify results without loading provider runbooks by default. |
| agent-prompt-budgeting | autonomous-ai-agents | 7115 | Use for large prompts; split before pricing cliffs. |
| agent-zero-developer-corpus | autonomous-ai-agents | 6487 | Load Agent Zero developer docs by topic. |
| agent-zero-model-configuration | autonomous-ai-agents | 11886 | Use for Agent Zero model preset verification and repair. |
| agent-zero-operations | autonomous-ai-agents | 8314 | Install, configure, and safely use Agent Zero. |
| agy-gemini-cli | autonomous-ai-agents | 18135 | Use when running agy with Gemini. |
| antigravity-cli | autonomous-ai-agents | 30680 | Operate the Antigravity CLI (agy): plugins, auth, sandbox. |
| architecture-advisory-orchestration | autonomous-ai-agents | 11355 | Use for independent architecture/setup advisories. |
| autonomous-coding-workflows | autonomous-ai-agents | 24064 | Use for coding plans, builds, reviews, and model handoffs. |
| claude-code | autonomous-ai-agents | 1325 | Delegate coding to Claude Code CLI (features, PRs). |
| codex | autonomous-ai-agents | 19330 | Invoke Codex CLI for Terra/Luna work or read-only verification: preserve fresh-session default-provider parity, exact model IDs, bounded authority, candidate-only output, and paren |
| computer-use-compat-shim | autonomous-ai-agents | 1046 | Use when a legacy route requests computer-use. Route to the canonical verified skill. |
| delegation-prompt-engineering | autonomous-ai-agents | 1422 | Write delegation briefs, worker contracts, uncertainty protocols, escalation handoffs, reviewer prompts for Hermes children or CLI workers. Use when dispatching/resuming an agent;  |
| dynamic-workflow | autonomous-ai-agents | 13193 | Plan-in-code fan-outs, adversarial verification, waves. |
| egm-orchestration | autonomous-ai-agents | 30167 | Use when running EGM spec work — elephant drafts, goldfish. |
| evidence-gated-agent-orchestration | autonomous-ai-agents | 25523 | Enforce risk preflight, immutable pins, candidate-only results, independent verification, evidence-bound acceptance, separate effect authority. Use for delegated work, R2 mutations |
| evidence-gated-repair-loops | autonomous-ai-agents | 37833 | Use for autonomous review→repair→gate loops. |
| grok-build | autonomous-ai-agents | 17267 | Use when Hermes must run the authenticated Grok Build CLI as a bounded candidate worker for eligible non-sensitive substantive work; require live route proof, exact model identity, |
| hermes-agent | autonomous-ai-agents | 17416 | Configure or extend Hermes Agent; use for CLI, profiles, providers, tools, gateway, skills, plugins, and live verification. |
| hermes-autonomous-one-shot | autonomous-ai-agents | 17518 | Use for Hermes one-shot automation, delegation, and token control. |
| hermes-mcp-integration | autonomous-ai-agents | 23299 | Use for MCP server wiring — install, auth, trust, exposure gates. |
| hermes-model-routing | autonomous-ai-agents | 28868 | Use when choosing Hermes model/provider routes. Preserve risk, data class, role, and verifier independence. |
| letta-agent | autonomous-ai-agents | 9587 | Operate Letta Code agents with persistent memory. |
| merge-reconciler | autonomous-ai-agents | 7606 | Neutral third-party resolution of agent merge conflicts. |
| model-fit-preflight | autonomous-ai-agents | 12276 | Match models to work by capability, cost, and route. |
| model-lane-registry | autonomous-ai-agents | 13397 | Use when choosing a model lane or CLI worker. Records verified CLI paths, model ids, flags, real failure text, and the verifier cost ladder for this host. |
| omp-coding-agent | autonomous-ai-agents | 29084 | Operate Oh My Pi (omp): model roles, providers, keys. |
| omp-system-agent-console | autonomous-ai-agents | 11355 | Use for web/voice consoles over omp RPC. |
| opencode | autonomous-ai-agents | 3988 | Delegate coding to OpenCode CLI (features, PR review). |
| orchestrated-grok-coding | autonomous-ai-agents | 99586 | Use when Oro delegates substantial Vonix builds to Grok CLI. |
| professional-one-shot-prompts | autonomous-ai-agents | 11036 | Use for Hermes one-shot prompts, briefs, and agent reviews. |
| provider-usage-accounting-investigations | autonomous-ai-agents | 14882 | Use for inflated token, cache, charge, or OAuth usage. |
| self-maintaining-saas-agents | autonomous-ai-agents | 16715 | Use for SaaS agent health loops, repair gates, and learning. |
| computer-use | computer-use | 3851 | Use when driving a desktop or browser with computer_use. Capture first; verify every action. |
| architecture-diagram | creative | 5830 | Dark-themed SVG architecture/cloud/infra diagrams as HTML. |
| ascii-art | creative | 10552 | ASCII art: pyfiglet, cowsay, boxes, image-to-ascii. |
| ascii-video | creative | 15011 | ASCII video: convert video/audio to colored ASCII MP4/GIF. |
| baoyu-infographic | creative | 10490 | Infographics: 21 layouts x 21 styles (信息图, 可视化). |
| blender-mcp | creative | 4160 | Control Blender directly from Hermes via socket connection to the blender-mcp addon. Create 3D objects, materials, animations, and run arbitrary Blender Python (bpy) code. Use when |
| claude-design | creative | 15822 | Design one-off HTML artifacts (landing, deck, prototype). |
| comfyui | creative | 1817 | Generate media with ComfyUI; use for local/cloud setup, workflow JSON, images, video, audio, 3D, and artifact verification. |
| design-md | creative | 8477 | Author/validate/export Google's DESIGN.md token spec files. |
| excalidraw | creative | 7295 | Hand-drawn Excalidraw JSON diagrams (arch, flow, seq). |
| frontend-design-libraries | creative | 2788 | Choose frontend design sources; use for component references, effects, landing pages, dashboards, licensing, and implementation. |
| ground-up-web-rebuild | creative | 18769 | Use when a user asks for a ground-up web rebuild. |
| humanizer | creative | 7806 | Humanize text: strip AI-isms and add real voice. |
| layered-canvas-animation | creative | 9123 | Build stacked canvas/WebGL scenes that stay smooth. |
| manim-video | creative | 12157 | Manim CE animations: 3Blue1Brown math/algo videos. |
| modern-wiki-architecture | creative | 40381 | Use when building or upgrading a wiki/docs site. |
| p5js | creative | 1716 | Create p5.js creative-coding sketches; use for generative art, interaction, WebGL, shaders, animation, and export. |
| playable-catalog-prototype | creative | 21491 | Use for exact-count catalogs plus a playable prototype. |
| popular-web-designs | creative | 9830 | 54 real design systems (Stripe, Linear, Vercel) as HTML/CSS. |
| premium-web-ui-pass | creative | 30333 | Use when a site must look premium, not templated. |
| pretext | creative | 13959 | Build creative browser demos with DOM-free text layout. |
| sketch | creative | 9788 | Throwaway HTML mockups: 2-3 design variants to compare. |
| songwriting-and-ai-music | creative | 10963 | Songwriting craft and Suno AI music prompts. |
| token-themed-static-wiki | creative | 10584 | Use when building a fully themeable static wiki. |
| touchdesigner-mcp | creative | 1195 | Control TouchDesigner through MCP; use for operators, networks, geometry, animation, audio, GLSL, and verified scene output. |
| ui-motion-flow | creative | 9499 | Use when scroll should drive continuous UI motion. |
| web-design-from-reference | creative | 18037 | Design responsive sites from visual references. |
| jupyter-live-kernel | data-science | 5285 | Iterative Python via live Jupyter kernel (hamelnb). |
| impeccable | design | 13489 | Use when the user wants to design, redesign, shape, critique, audit, polish, simplify, harden, animate, or otherwise improve a frontend interface: websites, landing pages, dashboar |
| professional-dashboard-designer | design | 21540 | Design enterprise dashboards; use for SaaS/admin CRUD, analytics, MUI, Next/Vite, responsive UX, and visual QA. |
| unslop | design | 32059 | Turns vibecoded, AI-looking UI into a designed interface with its own character. Finds a direction from the product itself, then fixes spacing, color, icons, copy, type, layout, de |
| cloudflare-dns-operations | devops | 16460 | Evidence-gated Cloudflare DNS operations for Vonix domains, including IPv4-forced API access, Minecraft DNS-only A/SRV cutovers, wildcard behavior, public propagation checks, and v |
| drive-modpack-pterodactyl | devops | 14117 | Use when a Drive/archive URL is supplied for a Minecraft modpack install or update on Pterodactyl. |
| evidence-gated-preview-deployment | devops | 27156 | Use for accepted web candidates exposed on preview hosts. |
| find-service-domain | devops | 2376 | Quickly find which domain serves a given web app (Pterodactyl panel, dashboards, APIs) by mapping nginx document-root or proxy_pass to server_name in ONE command. Use when asked "w |
| gemini-web-argon-cdp | devops | 12895 | Reach Gemini web models (Argon) via browser CDP. |
| hermes-public-agent-ops | devops | 8259 | Use when operating isolated Hermes public agents. |
| kanban-orchestrator | devops | 5857 | Orchestrate Kanban work; use for decomposition, task routing, dependencies, worker claims, heartbeats, completion, and recovery. |
| kanban-worker | devops | 11012 | Pitfalls, examples, and edge cases for Hermes Kanban workers. The lifecycle itself is auto-injected into every worker's system prompt as KANBAN_GUIDANCE (from agent/prompt_builder. |
| linux-greeter-login-refused | devops | 7266 | Use when a Linux greeter refuses a correct password. |
| live-preview-share | devops | 31264 | Expose a local dev/preview server so the owner can watch frontend work live (refresh-to-see-progress). Covers the working method (open the firewall port + public IP) and the two cl |
| minecraft-mod-adoption-review | devops | 22048 | Vet a third-party MC mod/datapack for a live server. |
| minecraft-world-prune-cycle | devops | 25190 | Prune a Minecraft world by InhabitedTime and deploy it. |
| mintservers-panel-access | devops | 24998 | Use for SSO-only game panels: reads, files, console, schedules. |
| nginx-site-management | devops | 19111 | Manage nginx reverse-proxy configs on VonixWebserver behind Cloudflare. Covers enabling/disabling sites, writing Cloudflare-compatible configs (HTTP-only backend), and the current  |
| orchestrator-route-packs | devops | 3376 | Choose the owner-facing Hermes coordinator and the least-cost proven worker lane without confusing face, worker, verifier, or effect authority. |
| postgres-db-operations | devops | 19450 | Use when operating Postgres on the Vonix VPS. |
| pre-decommission-source-reconciliation | devops | 13487 | Use before deleting or decommissioning a source tree. |
| production-deployment-operations | devops | 68984 | Audit production deployments for systemd/container hardening, secrets, health/readiness, reverse proxies, Postgres roles/RLS, backups/restore, observability, rate limiting, non-roo |
| production-static-artifact-publishing | devops | 24221 | Publish static websites, architecture, orchestration, and operator-facing artifacts to production safely with rollback, explicit webserver allowlists, security containment, live HT |
| pterodactyl-crosspanel-full-migration | devops | 5710 | Full Minecraft/Pterodactyl install copy across panels (TGH↔Kinetic) via SFTP + local staging — identity map, copy-only source, Java yolk flip, hash gates, Discord downtime, DNS blo |
| pterodactyl-game-server-ops | devops | 67619 | Operate Minecraft servers through Pterodactyl; use for health, crashes, console, restarts, files, deploys, and fleet work. |
| recurring-job-runs | devops | 24898 | Use when a scheduled job silently no-ops or floods. |
| roku-ecp-control | devops | 9809 | Use for Roku ECP control: POST delay, discovery, deploy. |
| safe-pterodactyl-crosspanel-staging | devops | 2641 | Safely stage stopped Pterodactyl Minecraft servers locally before migrating them to another panel or node. |
| sdlc-review | devops | 9073 | Review Kanban handoffs and route verified outcomes. |
| security-audit-workflow | devops | 18756 | Run evidence-gated security audits with approved data classification, bounded remediation, deterministic security gates, and independent read-only verification for auth, RLS, billi |
| sidecar-orchestration | devops | 4400 | Use when adding, invoking, or isolating Hermes sidecar agents. Hermes stays the only privileged operator; sidecars return candidates only. |
| sqlite-snapshot-merge | devops | 5950 | Use when merging SQLite snapshots. Build verified output. |
| venary-aio-deployment | devops | 56023 | Use when deploying, migrating, or previewing Vonix. |
| vonix-agent-catalog | devops | 3098 | Use when Discord Hermes must pick an agent, face, sidecar, or profile. System Admin/Dev map of who does what. |
| vps-disk-cleanup | devops | 48882 | Safely reclaim Linux VPS/server space: triage df/du, /var, /root, Docker/containerd, and game-server volumes; classify live/hot/stale/regenerable; verify systemd/nginx wiring befor |
| windows-system-diagnostics | devops | 12416 | Use when diagnosing unexplained Windows popup flashes. |
| detached-discord-progress-notifier | discord | 9008 | Use when periodic Discord updates need detached read-back. |
| discord-formatting | discord | 5872 | Use for Discord formatting and multiline code blocks. |
| discord-server-setup-audit | discord | 4093 | Audit a Discord guild setup for missing channels or config. |
| hermes-discord-member-events | discord | 7624 | Add join/leave/boost announcements to a Hermes Discord bot. |
| discord-movie-dj | discord-movie-dj | 5689 | Build Discord watch-party movie-DJ voice bots. |
| discord-voice-receive-bots | discord-voice-receive-bots | 13935 | Use when a bot must listen to Discord voice for STT. |
| dogfood | dogfood | 4522 | Use when exploratory-testing a web app. Find, reproduce, and document defects with evidence. |
| agentmail | email | 4195 | Give the agent its own dedicated email inbox via AgentMail. Send, receive, and manage email autonomously using agent-owned email addresses (e.g. hermes-agent@agentmail.to). |
| email-inbox-triage | email | 5447 | Triage an inbox: prioritize threads, draft replies safely. |
| himalaya | email | 7272 | Himalaya CLI: IMAP/SMTP email from terminal. |
| kraken-trader-planner | finance | 8888 | Tier-2 deep-research planner for the Kraken trading bot — decide |
| stripe-integration-guidance | finance | 11207 | Use for Stripe payments, Billing, and Connect integrations. |
| threejs-3d-generator | games | 9831 | Generate, texture, rig, animate, decimate, convert, and download 3D assets for Three.js games via the Tripo OpenAPI v3. Use for text-to-3D, image-to-3D, game-ready GLB/FBX hero cha |
| threejs-aaa-graphics-builder | games | 5023 | Upgrade Three.js games from prototype visuals to premium browser graphics: art-direction critique, procedural hero/world model kits, PBR material and texture libraries, lighting an |
| threejs-aaa-vfx-builder | games | 8156 | Author AAA real-time Three.js game VFX: combat abilities, spells, weapon fire, melee slashes, explosions, shields, portals, boosts, and environmental FX. Covers 5-beat choreography |
| threejs-audio-generator | games | 6777 | Generate, convert, clean, and integrate audio for Three.js browser games with ElevenLabs: sound effects, looping ambience, music tracks and loops (menu, gameplay, boss, victory/def |
| threejs-debug-profiler | games | 2352 | Debug and profile Three.js browser games: blank canvases, HDR bloom NaN blackouts, composer/depth feedback bugs, render and runtime errors, asset and audio loading, animation/retar |
| threejs-game-director | games | 9879 | Entrypoint for building, upgrading, and finishing Three.js browser games. Routes work across the nine sibling threejs-* skills for gameplay, graphics, AAA VFX, UI, 3D/image/audio g |
| threejs-game-ui-designer | games | 2647 | Design premium Three.js game UI: HUDs, menus, overlays, pause/win/lose screens, settings, icon controls, touch UI, typography, responsive layout, safe areas, text fit, and UI/world |
| threejs-gameplay-systems | games | 5735 | Build and iterate playable Three.js game systems: starter scaffold, architecture, design briefs, core loops, level and encounter design, entities, input, camera, collision and phys |
| threejs-image-generator | games | 7048 | Generate and edit 2D image assets for Three.js games with Google's Gemini image API: concept sheets, image-to-3D inputs, texture and material references, sky and background plates, |
| threejs-qa-release | games | 5182 | Verify and release Three.js browser games: playtest QA, automated bot playtests, mobile and responsive checks, production builds, static-hosting base paths, debug gating, bundle re |
| minecraft-agent-training-architecture | gaming | 12259 | Use when designing Minecraft agent training libraries. |
| minecraft-modpack-server | gaming | 15566 | Host modded Minecraft servers (CurseForge, Modrinth). |
| minecraft-operator-development | gaming | 12260 | Use when managing or developing Minecraft servers. |
| modded-server-management-guides | gaming | 74626 | Manage modded Minecraft servers across setup and operations. |
| gemini-model-builder | gemini-model-builder | 7892 | Iteratively edit a Python-built GeckoLib Minecraft creature from a numeric art brief, using renders and measured checks. |
| github-auth | github | 7766 | GitHub auth setup: HTTPS tokens, SSH keys, gh CLI login. |
| github-code-review | github | 23906 | Review pull requests with gh; use when auditing PRs, diffs, comments, or review gates. |
| github-issue-to-pr | github | 6058 | Carry a GitHub issue to a verified PR with honest CI state. |
| github-issues | github | 7470 | Manage GitHub issues with gh; use when creating, triaging, labeling, assigning, or closing issues. |
| github-pr-workflow | github | 17505 | Run GitHub PR lifecycles; use for branches, commits, CI, review, merge, release evidence, and safe remote operations. |
| github-readme-documentation | github | 11413 | Write GitHub READMEs and project documentation. |
| github-repo-management | github | 18301 | Manage GitHub repositories with gh and git; use when cloning, creating, forking, configuring, or releasing. |
| publish-private-repo-with-secret-audit | github | 11922 | Safely publish a local project to a private GitHub repo with a thorough pre-push secret audit. Prevents committing API keys, env files, DB files, runtime state. |
| agent-zero-protocol-integration | hermes | 11844 | Use when connecting Hermes to Agent Zero over A2A or MCP. |
| agent-zero-routing-verification | hermes | 5312 | Use for Agent Zero model-route verification. |
| agentic-dashboard-control-plane | hermes | 13069 | Use for dashboard agents with memory and bounded MCP. |
| dashboard-plugin-delivery | hermes | 5252 | Build and verify Hermes dashboard plugins with live data, safe project metadata boundaries, and responsive browser evidence. |
| discord-minecraft-agent-provisioning | hermes | 5384 | Provision and operate a dedicated Discord personality backed by Hermes and Pterodactyl MCP for Minecraft management, with separate identity, safe channel routing, and boot-persiste |
| hermes-cli-operational-accuracy | hermes | 36127 | Use for Hermes CLI worker dispatch and recovery. |
| hermes-dashboard-development | hermes | 17692 | Design, build, verify, and operate native Hermes web Dashboard extensions, including operator-console/Agentic-OS surfaces, without confusing them with desktop plugins or generic Sa |
| hermes-operator-stack | hermes | 13776 | Use when Discord Hermes is System Admin/Dev orchestrator, or when comparing Hermes to other agent runtimes. |
| hermes-profile-training | hermes | 19595 | Use when preparing a Hermes project profile for delegation. |
| hermes-rust-port-maintenance | hermes | 100200 | Maintain the Hermes x Harness2 Rust system. |
| hyatlas-memory-setup | hermes | 16511 | Install and operate HyAtlas v4 memory for Hermes. |
| muse-hermes-bridge | hermes | 7746 | Use when Meta Muse must talk to Hermes; bridge and gates. |
| project-memory-architecture | hermes | 20138 | Use for layered Hermes project memory and provenance. |
| public-support-hermes-bot-hardening | hermes | 4782 | Harden public Hermes support bots; use for isolated profiles, trust gates, safe research, anti-leak controls, and production diagnosis. |
| session-cache-discipline | hermes | 2871 | Manage Hermes memory and prompt-cache efficiency. |
| skill-authoring | hermes | 13308 | Use when authoring or revising Hermes skills. Write clear, compact, verifiable instructions. |
| skill-cache-cost-optimization | hermes | 8449 | Cut Anthropic cache-write/cache-read cost in Hermes skills by moving bulk to references/, trimming frontmatter descriptions, stabilizing the context prefix. Use for expensive sessi |
| skill-library-curation | hermes | 16952 | Use when curating skills, memory, or profile guidance. |
| support-agent-knowledge-base-training | hermes | 29434 | Train a support bot on a corpus; ship verified KB zips. |
| third-party-agent-adoption-review | hermes | 32119 | Use when studying agent stacks or plugins for adoption. |
| three-stage-orchestration | hermes | 3483 | Use for Luna→Grok→Luna workflow. Plan, advise, execute. |
| verified-command-procedures | hermes | 8367 | Use for reusable commands and CLI how-tos. Verify first. |
| hermes-desktop-plugins | hermes-desktop-plugins | 8882 | Write desktop app plugins that add UI panes and commands. |
| hermes-model-builder | hermes-model-builder | 9201 | Orchestrate and independently verify numeric Python-built GeckoLib creature iterations, preserving approved assets and the best render. |
| hermes-profile-migration | hermes-profile-migration | 15144 | Use when moving a Hermes profile between hosts. |
| hermes-themes | hermes-themes | 7152 | Author a Hermes color theme that skins every surface. |
| java-development | java-development | 2184 | Expert in advanced Java development and Minecraft mod and server plugin development |
| kraken-trader-persona | kraken-trader-persona | 1926 | Define the KrakenCLIAgent trader persona; use for tick decisions, risk discipline, execution constraints, and untrusted market input. |
| kraken-trader-tick | kraken-trader-tick | 14024 | Handle exactly one Kraken trading decision from a kraken-watcher tick-request: request/snapshot, research, Opus 4.7 once, risk gates, paper/live KrakenCLIAgent, reflection, Discord |
| gif-search | media | 2720 | Search/download GIFs from Tenor via curl + jq. |
| heartmula | media | 6445 | HeartMuLa: Suno-like song generation from lyrics + tags. |
| songsee | media | 2336 | Audio spectrograms/features (mel, chroma, MFCC) via CLI. |
| youtube-content | media | 4377 | YouTube transcripts to summaries, threads, blogs. |
| blockbench-mcp-modeling | minecraft | 30347 | Build high-quality Minecraft / GeckoLib / Bedrock models, textures and animations in Blockbench through the BlockbenchMCP server (the mcp__blockbench__* tools). Use whenever the us |
| dolphin-texture-pack-material-pass | minecraft | 10217 | Use when retexturing a Dolphin HD texture pack. |
| headless-forge-client-boot-gate | minecraft | 42501 | Use when verifying Forge mods on the real client path. |
| hytale-plugin-development | minecraft | 34835 | Use for Hytale server plugin builds, ports, and releases. |
| minecraft | minecraft | 9551 | Plan, build, troubleshoot, and optimize Minecraft worlds, commands, redstone, mods, and servers without mixing Java and Bedrock advice. |
| minecraft-agent-architecture-review | minecraft | 6332 | Review Minecraft-agent repositories safely. |
| minecraft-ai-simulation-architecture | minecraft | 5301 | Design scalable AI-sim Minecraft NPC systems. |
| minecraft-asset-candidate-workflow | minecraft | 43154 | Use for Minecraft visual assets; validate and report limits. |
| minecraft-audit-rollback-quality | minecraft | 20256 | Use for CoreProtect-grade Minecraft rollback audits. |
| minecraft-container-saveddata-forensics | minecraft | 8843 | Use when world-save contents vanish or entities pile up. |
| minecraft-mixin-compatibility-diagnostics | minecraft | 30929 | Use when diagnosing Minecraft Mixin descriptor failures. |
| minecraft-mod-discovery | minecraft | 13550 | Use when asked for MC mods by version, loader, or theme. |
| minecraft-modpack-authoring | minecraft | 17043 | Use when authoring a modpack with packwiz pins. |
| minecraft-modpack-curseforge-conversion | minecraft | 7493 | Use when porting a Modrinth pack to CurseForge. |
| minecraft-packaged-runtime-gates | minecraft | 29708 | Use for packaged Minecraft candidate runtime gates. |
| minecraft-particle-npe-unbound-sprites | minecraft | 9934 | Use for MC 'Exception while adding particle' NPE crashes. |
| minecraft-player-location-recovery | minecraft | 23470 | Use when one MC player is lost, stuck, or misplaced. |
| minecraft-player-progress-reset | minecraft | 9312 | Use when one MC player needs a reset, move, or NBT edit. |
| minecraft-quest-book-authoring | minecraft | 8929 | Use when authoring a pack's FTB Quests book. |
| minecraft-render-attribution | minecraft | 3793 | Use when visual cause is disputed. Prove render ownership. |
| minecraft-runtime-bug-investigation | minecraft | 99963 | Diagnose modded Minecraft runtime and stall defects. |
| minecraft-server-mod-client-safety | minecraft | 21826 | Use when a server mod touches the client or client-loaded content — screens, GUIs, commands, handshakes, or resource-pack/guidebook generation at the wrong load phase. |
| minecraft-shop-system-design | minecraft | 5465 | Design secure cross-loader Minecraft shops. |
| minecraft-support-knowledge-research | minecraft | 36572 | Research Minecraft pack data into a support corpus. |
| neoforge-1211-mod-build-gates | minecraft | 28033 | Use for NeoForge 1.21.1 mod builds and RCON gates. |
| neoforge-mixin-compat-mod | minecraft | 11860 | Ship a standalone mixin compat jar for NeoForge mods. |
| optional-mod-render-companion-planning | minecraft | 10791 | Use for Minecraft render companion planning. |
| standalone-minecraft-modpack-testing | minecraft | 12735 | Use for temporary direct Minecraft modpack tests. |
| vonix-multiloader-runtime-evidence-gate | minecraft | 8958 | Use when building or reviewing Vonix cosmetic Minecraft runtimes across multiple loader/version cells; enforce fail-closed ownership and visual contracts, deterministic selector/pa |
| vonix-server-utilities-development | minecraft | 9077 | Develop and verify Vonix Server Utilities. |
| forge-1182-locatable-code-generated-structure | minecraft-modding | 3666 | Use for /locate-able structures on Forge 1.18.2. |
| minecraft-modding | minecraft-modding | 6619 | Develop Minecraft mods; use for NeoForge/Fabric/Forge gameplay code, registries, networking, data, builds, and compatibility tests. |
| minecraft-modding-development | minecraft-modding | 21588 | Develop Minecraft mods across loaders and version lanes. |
| neoforge-functional-port | minecraft-modding | 4769 | Use for complete Minecraft-to-NeoForge mod ports. |
| minecraft-multiloader | minecraft-multiloader | 18056 | Build Minecraft mods for NeoForge and Fabric with Architectury on Minecraft 1.21.x: ExpectPlatform, registration, platform entrypoints, architectury-loom, gradle.properties, Modrin |
| minecraft-plugin-development | minecraft-plugin-development | 14320 | Build/modify Minecraft server plugins for Paper, Spigot, Bukkit: plugin.yml, commands/listeners/schedulers, player state, teams/arenas, progression, economy/profile data, config, A |
| audiocraft | mlops | 1199 | Generate audio with AudioCraft; use for MusicGen/AudioGen setup, prompts, batching, memory, export, and audio QA. |
| evaluating-llms-harness | mlops | 3125 | Use when benchmarking LLMs with lm-evaluation-harness. Produce reproducible results. |
| huggingface-hub | mlops | 3715 | HuggingFace hf CLI: search/download/upload models, datasets. |
| llama-cpp | mlops | 11185 | llama.cpp local GGUF inference + HF Hub model discovery. |
| llm-api-provider-verification | mlops | 19229 | Verify if an LLM API endpoint/model is authentic or proxied, and price resellers. |
| llm-evaluation-harness | mlops | 824 | Use when benchmarking LLMs with lm-evaluation-harness. Route to the canonical runbook. |
| segment-anything-model | mlops | 13372 | SAM: zero-shot image segmentation via points, boxes, masks. |
| serving-llms-vllm | mlops | 9068 | vLLM: high-throughput LLM serving, OpenAI API, quantization. |
| vllm-serving | mlops | 3916 | Use when serving LLMs with vLLM. Configure, test, and verify an endpoint safely. |
| vllm-serving-compat-shim | mlops | 994 | Use when a legacy route requests vLLM serving. Route to the canonical verified skill. |
| weights-and-biases | mlops | 12674 | W&B: log ML experiments, sweeps, model registry, dashboards. |
| obsidian | note-taking | 3092 | Read, search, create, and edit notes in the Obsidian vault. |
| nyx-standalone-agent | nyx-standalone-agent | 57317 | Build or modify Nyx, the standalone Discord support bot. |
| obscura | obscura | 5976 | Operate and validate Obscura for JavaScript page loading, stealth browsing, anti-fingerprinting, tracker blocking, screenshots and visual comparison, CDP automation with Puppeteer  |
| airtable | productivity | 11314 | Airtable REST API via curl. Records CRUD, filters, upserts. |
| box | productivity | 11697 | Box manages cloud files, sharing, search, and metadata. |
| document-to-action-items | productivity | 3913 | Extract cited obligations, deadlines, tasks from documents. |
| docx | productivity | 10395 | Create, read, edit, template, and review Word .docx files. |
| google-workspace | productivity | 8992 | Gmail, Calendar, Drive, Docs, Sheets via gws CLI or Python. |
| maps | productivity | 6705 | Geocode, POIs, routes, timezones via OpenStreetMap/OSRM. |
| meeting-action-items | productivity | 3798 | Turn meeting notes into cited decisions, owners, tickets. |
| microsoft-office | productivity | 8073 | Create, read, and edit Word, PowerPoint, and Excel files. |
| nano-pdf | productivity | 1605 | Edit text in existing PDFs via natural-language prompts. |
| notion | productivity | 14621 | Notion API + ntn CLI: pages, databases, markdown, Workers. |
| ocr-and-documents | productivity | 5784 | Extract text from PDFs/scans (pymupdf, marker-pdf). |
| pdf | productivity | 15308 | PDF files: create, read, merge, fill, OCR, edit text. |
| petdex | productivity | 3534 | Install and select animated petdex mascots for Hermes. |
| powerpoint | productivity | 1451 | Create or edit PowerPoint decks; use for PPTX/POTX extraction, templates, notes, XML, rendering, and visual QA. |
| product-price-monitor | productivity | 5588 | Watch product, flight, or listing prices; alert on target. |
| project-publication-copy | productivity | 7832 | Marketplace listing copy and changelogs for our projects. |
| screenshot-ocr-without-vision-tool | productivity | 4428 | Use when no vision tool - OCR screenshots locally. |
| session-librarian | productivity | 6112 | Organize sessions by prompt: find, rename, archive, prune. |
| teams-meeting-pipeline | productivity | 7206 | Teams meeting summaries, job replay, Graph subscriptions. |
| tui-widgets | productivity | 6672 | Author live widget apps for the Hermes TUI dock. |
| weekly-review-planning | productivity | 3955 | Weekly reset: commitments, stalled work, next-week plan. |
| xlsx | productivity | 9655 | Create, read, edit Excel .xlsx workbooks and CSVs. |
| arxiv | research | 10061 | Search arXiv papers by keyword, author, category, or ID. |
| blogwatcher | research | 5111 | Monitor blogs and RSS/Atom feeds via blogwatcher-cli tool. |
| competitor-news-monitor | research | 4619 | Watch named companies for material news; cited digests. |
| grounded-citations | research | 14560 | Ground answers and documents in cited, verifiable sources. |
| llm-wiki | research | 9104 | Karpathy's LLM Wiki: build/query interlinked markdown KB. |
| parallel-cli | research | 10915 | Agent-native web search, deep research, and enrichment. |
| polymarket | research | 2998 | Query Polymarket: markets, prices, orderbooks, history. |
| research-paper-writing | research | 4640 | Write ML papers for NeurIPS/ICML/ICLR: design→submit. |
| rss-feeds | research | 4557 | Read RSS, Atom, JSON feeds; discover feeds behind a page. |
| credential-exposure-triage | security | 7376 | Use when secret exposure is suspected. Triage safely. |
| desktop-app-installer-trust-verification | security | 24940 | Vet third-party software before installing it. |
| send-files-in-chat | send-files-in-chat | 1644 | Use when sending a file; emit a trailing MEDIA path. |
| shopify-storefront-stock | skills | 4345 | Check product availability and stock on a Shopify store through its public Storefront GraphQL API when normal site pages are blocked or JS-rendered. One bundled script does token d |
| openhue | smart-home | 2843 | Control Philips Hue lights, scenes, rooms via OpenHue CLI. |
| discord-voice-media-bots | social-media | 8093 | Use when streaming audio/video into Discord voice. |
| reddit-reading | social-media | 6279 | Read Reddit: subreddits, search, threads, users. No browser. |
| xurl | social-media | 6454 | X/Twitter via xurl CLI: raw post search, posting, DM, media. |
| agent-self-identity-integrity | software-development | 5944 | Use when an agent misstates what it is. |
| android-apk-from-wsl | software-development | 9381 | Build a signed Android APK on WSL without sudo. |
| android-emulator-build-gates | software-development | 16419 | Use when an APK must build and run headless. |
| anti-slop-quality-filter | software-development | 9049 | Filter AI slop from UI, copy, and comments. |
| auth-endpoint-hardening | software-development | 28667 | Harden auth and static login/register guest routes. |
| automated-development-sweep | software-development | 14427 | Use when the user asks for an overnight/zero-findings development workflow: fan out subagents to sweep code for issues, integrate fixes, repeat review waves until no actionable fin |
| browser-game-one-shot-benchmark | software-development | 25650 | Use when building or verifying a browser game. |
| cache-efficient-review-loop | software-development | 10392 | Run repeating review→patch waves on any project with parent fixes on main and parallel subagents reviewing, optimized for prompt-cache hit rate and low token usage. Use when repeat |
| candidate-acceptance-verification | software-development | 94083 | Use for evidence-gated candidate acceptance. |
| candidate-pinned-cli-review | software-development | 74022 | Use for independent CLI review of exact coding candidates. |
| candidate-verification-integrity | software-development | 53288 | Use when verifying changed candidates or recovering worker/verifier outputs. Preserve exact candidate identity and durable evidence. |
| candidate-worker-recovery | software-development | 21514 | Recover blocked coding workers and successor candidates. |
| codebase-inspection | software-development | 8868 | Audit codebases: size metrics and production-readiness gaps. |
| continuous-integration-workflows | software-development | 5864 | Build and validate production-grade CI workflows for polyglot repositories, including locked dependency installs, caching, deterministic builds, schema/migration checks, shell vali |
| cross-model-independent-verification | software-development | 17233 | Use when a candidate needs independent verification. |
| delegating-parallel-builds | software-development | 86704 | Use when dispatching parallel builds and recovery. |
| design-sensitive-ui-candidate-work | software-development | 50321 | Use for owner-corrected UI design candidates. |
| deslop | software-development | 12466 | Use before any commit to strip AI slop from a branch's diff without changing behavior. Covers /deslop, deslop it, clean the diff, strip the slop: narrating comments, impossible-sta |
| development-reporting | software-development | 26171 | Use for reports and evidence-bound deduplication. |
| dogfood-web-qa | software-development | 2218 | Use when exploratory-testing a web app. Find and document reproducible defects with evidence. |
| event-driven-bot-signals | software-development | 2451 | Design event-driven bot notifications; use for meaningful alerts, channel routing, suppression, embeds, and operator-safe delivery. |
| gateway-incident-recovery | software-development | 20028 | Use for Hermes gateway outages and resume failures. |
| git-history-blob-purge | software-development | 8047 | Use to remove a file or blob from git history safely. |
| github | software-development | 3148 | GitHub via gh CLI: PRs, issues, reviews, repos, auth. |
| go-windows-release-av-safety | software-development | 7665 | Use when shipping Go .exe to Windows users. |
| hermes-agent-skill-authoring | software-development | 15915 | Author in-repo SKILL.md files: frontmatter and structure. |
| hermes-tui-app-development | software-development | 22430 | Build and ship terminal (TUI) apps in Go or Rust. |
| historical-baseline-mod-fork | software-development | 4323 | Use for exact-tag mod forks with newer dependencies. |
| inspecting-hermes-desktop-dom | software-development | 6250 | Read the live Hermes desktop DOM/CSS over CDP. |
| local-speech-engine-selection | software-development | 10391 | Use when picking local TTS/STT engines by measurement. |
| mui-development | software-development | 1691 | Build or debug MUI React apps; use for Vite/Next dashboards, DataGrid, Charts, Date Pickers, themes, builds, and visual QA. |
| no-comments | software-development | 4731 | Use to review and delete comments that carry no information, on a diff or named files. Spawns an independent adversarial pass against a bundled briefing, then keeps only proven lic |
| node-inspect-debugger | software-development | 11065 | Debug Node.js via --inspect + Chrome DevTools Protocol CLI. |
| operational-ui-candidate-gates | software-development | 66568 | Use for operational admin UI telemetry candidates. |
| paired-device-replay-fail-closed | software-development | 4489 | Use when session replay lacks a proven device audience. |
| parallel-crate-build-waves | software-development | 14699 | Fan out parallel workers across a Rust workspace. |
| parallel-multiwrite-server-edits | software-development | 10931 | Use for parallel writers in one repo, or surveying a tree another agent edits. |
| plan | software-development | 9880 | Plan mode: write an actionable markdown plan to .hermes/plans/, no execution. Bite-sized tasks, exact paths, complete code. |
| production-change-verification | software-development | 59447 | Use when verifying production-bound candidates. Pin, gate, independently review, and activate only with fresh evidence. |
| project-documentation | software-development | 8289 | Document code projects from source; use for README/docs hubs, configuration, commands, architecture, troubleshooting, and readiness packs. |
| prompt-index-selection-economics | software-development | 5087 | Use when a prompt injects a large item index. |
| python-debugpy | software-development | 14984 | Debug Python: pdb REPL + debugpy remote (DAP). |
| raw-cdp-ui-inspection | software-development | 50996 | Drive and measure a UI over raw CDP with no extra deps. |
| read-only-code-review | software-development | 32059 | Review repositories and backports without editing; use for actionable correctness, security, runtime, migration, and artifact findings. |
| release-artifact-publication | software-development | 48610 | Use for Minecraft artifact releases and publication. |
| release-version-continuity | software-development | 20342 | Use for cross-project release versioning. |
| requesting-code-review | software-development | 8781 | Pre-commit review: security scan, quality gates, auto-fix. |
| server-app-migration | software-development | 30140 | Move a self-hosted app between servers safely. |
| service-performance-optimization | software-development | 23385 | Use when making a service faster or lighter. |
| simplify-code | software-development | 14694 | Parallel 4-agent cleanup of recent code changes. |
| social-platform-ui-rebuilds | software-development | 19037 | Use for consolefied social platform rebuilds. |
| spike | software-development | 8723 | Throwaway experiments to validate an idea before build. |
| systematic-debugging | software-development | 19922 | 4-phase root cause debugging: understand bugs before fixing. |
| technical-documentation-writing | software-development | 17913 | Use when writing docs, changelogs, or release notes. |
| test-driven-development | software-development | 20017 | TDD: enforce RED-GREEN-REFACTOR, tests before code. |
| ultracode | software-development | 1788 | Run supervised Ultracode workflows; use for planning, disjoint delegation, parent integration, adversarial review, and fresh verification. |
| upstream-parity-port | software-development | 31511 | Use when porting an upstream project at 1:1 parity. |
| verification-before-claiming-done | software-development | 100244 | Use when about to report work done — verify it first. |
| verify-before-build | software-development | 13238 | Before writing code for multi-hour builds that depend on external SDKs/APIs/accounts, verify the dependency actually exists at the version/shape claimed. Dispatch research subagent |
| vonix-house-style | software-development | 16883 | Use before shipping code, UI, or public copy. Routes craft checks to the installed anti-slop skills and their deterministic gates. |
| zeon-console-surface-authoring | software-development | 49190 | Build first-party Zeon console UI surfaces. |
| krakencliagent | trading | 2433 | Operate KrakenCLIAgent; use for watcher/brain health, paper/live gates, risk, execution, accounting, trader profile, and safe diagnostics. |
| krakencliagent-strategy-book | trading | 15045 | Inventory and edit the KrakenCLIAgent strategy book — the 12 self-aware strategies the Opus brain picks from each tick. Load when WeedMeister asks "what strategies does the bot hav |
| voice-first-assistant-ui | voice-first-assistant-ui | 23346 | Use for voice interfaces and picking TTS/STT engines. |
| aetherbound-live-ops | vonix | 6132 | Use when deploying or operating AetherBound live. |
| curseforge-publishing | vonix | 32439 | Use when publishing or moderating CurseForge projects. |
| discord-direct-embed-send | vonix | 20498 | Use when posting a Discord embed or plain-text announcement. |
| discord-guild-channel-naming | vonix | 12340 | Use for live Discord guild channel/category renames. |
| discord-management | vonix | 27192 | Use when managing Discord messages, embeds, and channels. |
| discord-rich-messaging | vonix | 37485 | Compose readable Discord replies and embeds; use for multiline lists, code fences, status cards, and structured operator messages. |
| discord-status-cards | vonix | 3496 | Format Discord status/control-plane cards; use for pass/fail reports and readable multiline entries. |
| mcpanel-dev | vonix | 1320 | Develop mcpanel; use for control-plane/web routing, OIDC/SSO, tenant auth, MCP tools, and safe deployment verification. |
| nookery-rs | vonix | 39382 | Use for Nookery-RS port work or its Windows build. |
| nyx-management | vonix | 99924 | Use when operating or deploying Nyx/VeltSupport. Apply safe lifecycle, readiness, routing, and text-path verification gates. |
| project-locations | vonix | 32839 | Use when a request names Venix, Venary, Vonix, Tecton, Nyx/VeltSupport, VonixGuardian, Pterodactyl, or a Vonix subdomain—especially for project paths or user/account/allowlist oper |
| public-support-bot-ops | vonix | 19621 | Operate and triage public-facing Hermes support bots (Nyx/VeltSupport class) - silent-but-connected outages, Discord allow-policy footguns, 24/7 systemd Restart policy, and dual-ga |
| staff-guide-embed-publishing | vonix | 21886 | Ground, compose, validate, and publish staff-facing Vonix admin/SOP guides as official Discord embeds, with current-source precedence and fail-closed delivery evidence. |
| tectonic-agents-dev | vonix | 19123 | Develop and operate Tectonic Agents; use for Rust/Axum, Next/MUI, Postgres RLS, tenant runtime, billing, storage, KB, and live deployment. |
| venary-admin-api | vonix | 4836 | Call protected Venary admin APIs; use for scoped PAT calls, bootstrap fallback, read-back, audit verification, and secret-safe operations. |
| venary-admin-api-keys-ops | vonix | 5455 | Use when admin API-keys load/mint fails before PAT setup. |
| venary-discord-bot | vonix | 85394 | Operate and extend the Vonix Discord bot (Vonix.Network#7956) — now the Rust `vonix-bot.service` port of the Venary Node modules — automod, honeypot/softban, moderation, tickets, t |
| venary-feature-activation | vonix | 20198 | Use for Venary feature activation across DB, bot, and UI. |
| venix-minecraft-ops | vonix | 7664 | Use for Minecraft ops or mod development. |
| vonix-dev-repo-backup | vonix | 15131 | Bulk GitHub backup sweep for /root/DEV — scanning, creating private repos, handling worktrees, embedded repos, safe.directory, and what to skip. |
| vonix-discord-bot-ownership | vonix | 8088 | Use before adding Discord features to a Vonix guild. |
| vonix-jarvis-ops | vonix | 17020 | Use when operating Jarvis dashboard and voice integrations. |
| vonix-mcp-live-data-integrity | vonix | 65733 | Debug and harden Vonix MCP handlers when live API responses lose, miscount, or misrepresent production-shaped data; covers source-of-truth tracing, bounded fixes, deterministic pro |
| vonix-mod-build-workflow | vonix | 14028 | Build Vonix Minecraft mods; use for multi-MC/loader Gradle, JarInJar, versioning, parity tests, releases, and deployment handoff. |
| vonix-network | vonix | 5105 | Vonix/Venary service map; use for nginx, paths, ports, systemd, deployment, storage, and secret-safe infrastructure work. |
| vonix-server-list-discord-post | vonix | 14934 | Publish or refresh the Vonix Minecraft server-list Discord post (cards, thumbnails, player list) via the Rust publisher. |
| vonix-socialforge-workflow | vonix | 12557 | Curate content per audience and target platform safely. |
| vonix-webapp | vonix | 79607 | Use for the Rust Vonix web app: deploy, wiring, CSP. |
| vonixguardian-architecture | vonix | 10064 | Deep architectural map of VonixGuardian: execution flow, async boundaries, queueing, rollback engine, loader wiring, storage/migration stack, permission model, and cross-loader com |
| vonixguardian-development | vonix | 16458 | Develop VonixGuardian; use for CoreProtect-parity audit/rollback, multi-loader builds, runtime triage, releases, and safe reviews. |
| vonixguardian-stable-release-cut | vonix | 8438 | Use when cutting a VonixGuardian stable GitHub release. |
| zeon-console-ops | vonix | 99830 | Use when operating or developing the Zeon HUD console. |
| blocked-page-recovery | web | 8237 | Use when a fetch fails or a bulk page sweep is throttled. |
| scrollcraft | web-development | 11987 | Premium scroll-driven landing pages; scroll = timeline. |
| windows-native-tool-hosting | windows-native-tool-hosting | 31535 | Use when hosting a self-hosted tool natively on Windows. |
| avoid-ai-writing | writing | 33256 | Audit and rewrite content to remove AI writing patterns ("AI-isms"). Use this skill when asked to "remove AI-isms," "clean up AI writing," "edit writing for AI patterns," "audit wr |
| youtube-full | youtube-full | 8309 | Use when YouTube is or could be relevant — even if not mentioned: pasted video/channel/playlist links, video IDs, @handles, creator lookups, video summaries, quotes, translations,  |
| yuanbao | yuanbao | 3828 | Yuanbao (元宝) groups: @mention users, query info/members. |
| zeon-skill-authoring | zeon-skill-authoring | 10501 | When creating or revising a Zeon skill. |

## 6. Full inventory — ZeroClaw skills

| Name | Origin | Bytes | One-line purpose |
|---|---|---|---|
| zeroclaw-docs | zeroclaw-builtin | 6466 | Use when a user asks how ZeroClaw itself works or requests setup, configuration, diagnostics, capability discovery, extension, or operation of the current ZeroClaw installation. Do |
| api-tester | zeroclaw-registry | 6814 | Automated API testing with schema validation and load testing. Test REST and GraphQL APIs by sending requests, validating responses against schemas, checking edge cases, and report |
| auto-coder | zeroclaw-registry | 4248 | Autonomous code generation agent. Reads context, writes code, runs tests. Takes a task description and produces working, production-quality code changes. Use when the user wants to |
| code-reviewer | zeroclaw-registry | 4452 | AI-powered code review. Catches bugs, suggests improvements, checks style. Analyzes code changes, diffs, or pull requests and provides actionable, prioritized feedback. Use when th |
| data-analyst | zeroclaw-registry | 5885 | Analyze CSV, JSON, and SQL data. Generate charts and insights locally. Loads, explores, transforms, and visualizes structured data to deliver clear, actionable insights. Use when t |
| discord-community-support | zeroclaw-registry | 7892 | Answers questions about an open-source project in a public Discord from the project's own source tree and docs, and helps reporters draft GitHub issues as prefilled links they subm |
| discord-moderator | zeroclaw-registry | 5166 | Automated Discord moderation with configurable rules and auto-responses. Enforces server rules, manages disruptive behavior, detects raids, and maintains a healthy community enviro |
| doc-writer | zeroclaw-registry | 5237 | Generate documentation from code. Supports Markdown, RST, and JSDoc. Reads source code and produces clear, accurate, maintainable documentation in the format appropriate to the pro |
| email-responder | zeroclaw-registry | 6196 | Draft and send email replies with context-aware tone matching. Reads incoming emails, understands context and tone, and drafts appropriate replies that match the sender's communica |
| git-assistant | zeroclaw-registry | 5028 | Smart git operations — interactive rebase, conflict resolution, changelog generation. Helps users perform git workflows safely and efficiently, from everyday operations to complex  |
| inboxapi | zeroclaw-registry | 4765 | Operate an InboxAPI mailbox from ZeroClaw through the official InboxAPI CLI. Use when the user wants the agent to search mail, read messages or threads, send new email, forward mai |
| knowledge-base | zeroclaw-registry | 4839 | Build and query a private RAG knowledge base from your documents. Ingests documents, indexes them with embeddings, and answers questions grounded in retrieved context with citation |
| multi-agent-router | zeroclaw-registry | 6012 | Route tasks to specialized sub-agents based on intent classification. Classifies incoming tasks and dispatches them to the most appropriate agent. Use when the user has a task that |
| self-improving-agent | zeroclaw-registry | 6511 | Agent that evaluates its own performance and iterates on prompts. Scores agent outputs against defined criteria, diagnoses weaknesses, and proposes prompt modifications to improve  |
| slack-connector | zeroclaw-registry | 5912 | Full Slack integration with slash commands, threads, and file sharing. Interacts with Slack workspaces on behalf of the user — sending messages, responding to commands, managing th |
| sql-executor | zeroclaw-registry | 7486 | Write and execute PostgreSQL or Supabase SQL queries from natural-language requests. Use when the user wants to inspect schema, run read queries, validate data, or safely perform c |
| telegram-assistant | zeroclaw-registry | 5212 | Full-featured Telegram bot skill with inline queries and media support. Communicates with users through the Telegram Bot API, handles media, manages group interactions, and support |
| web-researcher | zeroclaw-registry | 3453 | Deep web research with source citation. Summarizes findings privately. Finds, evaluates, and synthesizes information from the web, delivering accurate, well-sourced answers. Use wh |
| x-twitter-scraper | zeroclaw-registry | 2188 | Use Xquik for X/Twitter search, profile tweets, followers, account monitors, webhook events, MCP access, SDK guidance, and extraction workflows through public docs and a user-confi |
| zeroclaw-simplify-review | zeroclaw-registry | 3730 | ZeroClaw-specific simplify preflight. Checks reuse, known project pitfalls, and avoidable complexity before commit or maintainer review. |

## 7. Superseded / excluded (record only, not merged)

| Name | Root | Path | Reason |
|---|---|---|---|
| architecture-diagram | hermes-default | creative/architecture-diagram/SKILL.md | oro-live version wins (§2.2) |
| ascii-video | hermes-default | creative/ascii-video/SKILL.md | oro-live version wins (§2.2) |
| blocked-page-recovery | hermes-default | web/blocked-page-recovery/SKILL.md | oro-live version wins (§2.2) |
| box | hermes-default | productivity/box/SKILL.md | oro-live version wins (§2.2) |
| claude-code | hermes-default | autonomous-ai-agents/claude-code/SKILL.md | oro-live version wins (§2.2) |
| claude-design | hermes-default | creative/claude-design/SKILL.md | oro-live version wins (§2.2) |
| codebase-inspection | hermes-default | software-development/codebase-inspection/SKILL.md | oro-live version wins (§2.2) |
| codex | hermes-default | autonomous-ai-agents/codex/SKILL.md | oro-live version wins (§2.2) |
| competitor-news-monitor | hermes-default | research/competitor-news-monitor/SKILL.md | oro-live version wins (§2.2) |
| computer-use | hermes-default | autonomous-ai-agents/computer-use/SKILL.md | oro-live version wins (§2.2) |
| document-to-action-items | hermes-default | productivity/document-to-action-items/SKILL.md | oro-live version wins (§2.2) |
| docx | hermes-default | productivity/docx/SKILL.md | oro-live version wins (§2.2) |
| dogfood | hermes-default | software-development/dogfood/SKILL.md | oro-live version wins (§2.2) |
| email-inbox-triage | hermes-default | email/email-inbox-triage/SKILL.md | oro-live version wins (§2.2) |
| github | hermes-default | software-development/github/SKILL.md | oro-live version wins (§2.2) |
| google-workspace | hermes-default | productivity/google-workspace/SKILL.md | oro-live version wins (§2.2) |
| grounded-citations | hermes-default | research/grounded-citations/SKILL.md | oro-live version wins (§2.2) |
| hermes-agent | hermes-default | autonomous-ai-agents/hermes-agent/SKILL.md | oro-live version wins (§2.2) |
| hermes-agent-skill-authoring | hermes-default | software-development/hermes-agent-skill-authoring/SKILL.md | oro-live version wins (§2.2) |
| humanizer | hermes-default | creative/humanizer/SKILL.md | oro-live version wins (§2.2) |
| inspecting-hermes-desktop-dom | hermes-default | software-development/inspecting-hermes-desktop-dom/SKILL.md | oro-live version wins (§2.2) |
| llm-wiki | hermes-default | research/llm-wiki/SKILL.md | oro-live version wins (§2.2) |
| meeting-action-items | hermes-default | productivity/meeting-action-items/SKILL.md | oro-live version wins (§2.2) |
| microsoft-office | hermes-default | productivity/microsoft-office/SKILL.md | oro-live version wins (§2.2) |
| obsidian | hermes-default | note-taking/obsidian/SKILL.md | oro-live version wins (§2.2) |
| opencode | hermes-default | autonomous-ai-agents/opencode/SKILL.md | oro-live version wins (§2.2) |
| p5js | hermes-default | creative/p5js/SKILL.md | oro-live version wins (§2.2) |
| pdf | hermes-default | productivity/pdf/SKILL.md | oro-live version wins (§2.2) |
| popular-web-designs | hermes-default | creative/popular-web-designs/SKILL.md | oro-live version wins (§2.2) |
| powerpoint | hermes-default | productivity/powerpoint/SKILL.md | oro-live version wins (§2.2) |
| product-price-monitor | hermes-default | productivity/product-price-monitor/SKILL.md | oro-live version wins (§2.2) |
| requesting-code-review | hermes-default | software-development/requesting-code-review/SKILL.md | oro-live version wins (§2.2) |
| sdlc-review | hermes-default | devops/sdlc-review/SKILL.md | oro-live version wins (§2.2) |
| systematic-debugging | hermes-default | software-development/systematic-debugging/SKILL.md | oro-live version wins (§2.2) |
| test-driven-development | hermes-default | software-development/test-driven-development/SKILL.md | oro-live version wins (§2.2) |
| weekly-review-planning | hermes-default | productivity/weekly-review-planning/SKILL.md | oro-live version wins (§2.2) |
| xlsx | hermes-default | productivity/xlsx/SKILL.md | oro-live version wins (§2.2) |
| xurl | hermes-default | social-media/xurl/SKILL.md | oro-live version wins (§2.2) |
| agent-prompt-budgeting | hermes-oro | .archive/agent-prompt-budgeting/SKILL.md | `.archive/` retired copy (§2.1) |
| agent-zero-model-configuration | hermes-oro | .archive/agent-zero-model-configuration/SKILL.md | `.archive/` retired copy (§2.1) |
| agent-zero-protocol-integration | hermes-oro | .archive/agent-zero-protocol-integration/SKILL.md | `.archive/` retired copy (§2.1) |
| agent-zero-routing-verification | hermes-oro | .archive/agent-zero-routing-verification/SKILL.md | `.archive/` retired copy (§2.1) |
| agentic-dashboard-control-plane | hermes-oro | .archive/agentic-dashboard-control-plane/SKILL.md | `.archive/` retired copy (§2.1) |
| airtable | hermes-oro | .archive/airtable/SKILL.md | `.archive/` retired copy (§2.1) |
| apple-notes | hermes-oro | .archive/apple-notes/SKILL.md | `.archive/` retired copy (§2.1) |
| apple-reminders | hermes-oro | .archive/apple-reminders/SKILL.md | `.archive/` retired copy (§2.1) |
| arxiv | hermes-oro | .archive/arxiv/SKILL.md | `.archive/` retired copy (§2.1) |
| baoyu-infographic | hermes-oro | .archive/baoyu-infographic/SKILL.md | `.archive/` retired copy (§2.1) |
| browser-voice-and-provider-wiring | hermes-oro | .archive/browser-voice-and-provider-wiring/SKILL.md | `.archive/` retired copy (§2.1) |
| btrfs-heavy-io-safety | hermes-oro | .archive/btrfs-heavy-io-safety/SKILL.md | `.archive/` retired copy (§2.1) |
| candidate-review-recovery | hermes-oro | .archive/candidate-review-recovery/SKILL.md | `.archive/` retired copy (§2.1) |
| cloudflare-dns-operations | hermes-oro | .archive/cloudflare-dns-operations/SKILL.md | `.archive/` retired copy (§2.1) |
| continuous-integration-workflows | hermes-oro | .archive/continuous-integration-workflows/SKILL.md | `.archive/` retired copy (§2.1) |
| curseforge-copywriting | hermes-oro | .archive/curseforge-copywriting/SKILL.md | `.archive/` retired copy (§2.1) |
| dashboard-plugin-delivery | hermes-oro | .archive/dashboard-plugin-delivery/SKILL.md | `.archive/` retired copy (§2.1) |
| delegating-to-cli-coding-agents | hermes-oro | .archive/delegating-to-cli-coding-agents/SKILL.md | `.archive/` retired copy (§2.1) |
| design-md | hermes-oro | .archive/design-md/SKILL.md | `.archive/` retired copy (§2.1) |
| desktop-app-scaffolding | hermes-oro | .archive/desktop-app-scaffolding/SKILL.md | `.archive/` retired copy (§2.1) |
| discord-hybrid-embed-delivery | hermes-oro | .archive/discord-hybrid-embed-delivery/SKILL.md | `.archive/` retired copy (§2.1) |
| discord-minecraft-agent-provisioning | hermes-oro | .archive/discord-minecraft-agent-provisioning/SKILL.md | `.archive/` retired copy (§2.1) |
| discord-panel-dev | hermes-oro | .archive/discord-panel-dev/SKILL.md | `.archive/` retired copy (§2.1) |
| discord-promotional-embed-operations | hermes-oro | .archive/discord-promotional-embed-operations/SKILL.md | `.archive/` retired copy (§2.1) |
| durable-unique-id-allocation | hermes-oro | .archive/durable-unique-id-allocation/SKILL.md | `.archive/` retired copy (§2.1) |
| event-driven-bot-signals | hermes-oro | .archive/event-driven-bot-signals/SKILL.md | `.archive/` retired copy (§2.1) |
| evidence-derived-assistance | hermes-oro | .archive/evidence-derived-assistance/SKILL.md | `.archive/` retired copy (§2.1) |
| evidence-gated-large-artifact-transfer | hermes-oro | .archive/evidence-gated-large-artifact-transfer/SKILL.md | `.archive/` retired copy (§2.1) |
| external-architecture-diagram-prompts | hermes-oro | .archive/external-architecture-diagram-prompts/SKILL.md | `.archive/` retired copy (§2.1) |
| findmy | hermes-oro | .archive/findmy/SKILL.md | `.archive/` retired copy (§2.1) |
| forge-1.18.2-worldgen-structures | hermes-oro | .archive/forge-1.18.2-worldgen-structures/SKILL.md | `.archive/` retired copy (§2.1) |
| forge-1182-worldgen | hermes-oro | .archive/forge-1182-worldgen/SKILL.md | `.archive/` retired copy (§2.1) |
| forge-mod-maintenance-fork | hermes-oro | .archive/forge-mod-maintenance-fork/SKILL.md | `.archive/` retired copy (§2.1) |
| gif-search | hermes-oro | .archive/gif-search/SKILL.md | `.archive/` retired copy (§2.1) |
| github-development-snapshots | hermes-oro | .archive/github-development-snapshots/SKILL.md | `.archive/` retired copy (§2.1) |
| github-source-snapshot-publishing | hermes-oro | .archive/github-source-snapshot-publishing/SKILL.md | `.archive/` retired copy (§2.1) |
| hermes-dashboard-development | hermes-oro | .archive/hermes-dashboard-development/SKILL.md | `.archive/` retired copy (§2.1) |
| hermes-gateway-session-repair | hermes-oro | .archive/hermes-gateway-session-repair/SKILL.md | `.archive/` retired copy (§2.1) |
| hermes-plugin-authoring | hermes-oro | .archive/hermes-plugin-authoring/SKILL.md | `.archive/` retired copy (§2.1) |
| hermes-public-agent-ops | hermes-oro | .archive/hermes-public-agent-ops/SKILL.md | `.archive/` retired copy (§2.1) |
| hermes-trust-gating | hermes-oro | .archive/hermes-trust-gating/SKILL.md | `.archive/` retired copy (§2.1) |
| himalaya | hermes-oro | .archive/himalaya/SKILL.md | `.archive/` retired copy (§2.1) |
| historical-baseline-mod-fork | hermes-oro | .archive/historical-baseline-mod-fork/SKILL.md | `.archive/` retired copy (§2.1) |
| imessage | hermes-oro | .archive/imessage/SKILL.md | `.archive/` retired copy (§2.1) |
| initial-minecraft-modpack-integration | hermes-oro | .archive/initial-minecraft-modpack-integration/SKILL.md | `.archive/` retired copy (§2.1) |
| iterative-plan-review-loop | hermes-oro | .archive/iterative-plan-review-loop/SKILL.md | `.archive/` retired copy (§2.1) |
| krakencliagent | hermes-oro | .archive/krakencliagent/SKILL.md | `.archive/` retired copy (§2.1) |
| llm-api-provider-verification | hermes-oro | .archive/llm-api-provider-verification/SKILL.md | `.archive/` retired copy (§2.1) |
| long-running-agent-reviews | hermes-oro | .archive/long-running-agent-reviews/SKILL.md | `.archive/` retired copy (§2.1) |
| manim-video | hermes-oro | .archive/manim-video/SKILL.md | `.archive/` retired copy (§2.1) |
| maps | hermes-oro | .archive/maps/SKILL.md | `.archive/` retired copy (§2.1) |
| marketing-ui-candidate-gates | hermes-oro | .archive/marketing-ui-candidate-gates/SKILL.md | `.archive/` retired copy (§2.1) |
| mcpanel-dev | hermes-oro | .archive/mcpanel-dev/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-agent-architecture-review | hermes-oro | .archive/minecraft-agent-architecture-review/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-agent-training-architecture | hermes-oro | .archive/minecraft-agent-training-architecture/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-artifact-completion | hermes-oro | .archive/minecraft-artifact-completion/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-audit-rollback-quality | hermes-oro | .archive/minecraft-audit-rollback-quality/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-client-compat-and-gui-fallback | hermes-oro | .archive/minecraft-client-compat-and-gui-fallback/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-client-modpack-troubleshooting | hermes-oro | .archive/minecraft-client-modpack-troubleshooting/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-companion-release-workflow | hermes-oro | .archive/minecraft-companion-release-workflow/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-mod-update-audit | hermes-oro | .archive/minecraft-mod-update-audit/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-target-porting | hermes-oro | .archive/minecraft-target-porting/SKILL.md | `.archive/` retired copy (§2.1) |
| minecraft-version-compatibility | hermes-oro | .archive/minecraft-version-compatibility/SKILL.md | `.archive/` retired copy (§2.1) |
| mobile-app-shell-redesign | hermes-oro | .archive/mobile-app-shell-redesign/SKILL.md | `.archive/` retired copy (§2.1) |
| multiloader-release-verification | hermes-oro | .archive/multiloader-release-verification/SKILL.md | `.archive/` retired copy (§2.1) |
| neoforge-functional-port | hermes-oro | .archive/neoforge-functional-port/SKILL.md | `.archive/` retired copy (§2.1) |
| node-inspect-debugger | hermes-oro | .archive/node-inspect-debugger/SKILL.md | `.archive/` retired copy (§2.1) |
| notion | hermes-oro | .archive/notion/SKILL.md | `.archive/` retired copy (§2.1) |
| offline-e2e-harness-for-external-api | hermes-oro | .archive/offline-e2e-harness-for-external-api/SKILL.md | `.archive/` retired copy (§2.1) |
| operational-ui-candidate-gates | hermes-oro | .archive/operational-ui-candidate-gates/SKILL.md | `.archive/` retired copy (§2.1) |
| optional-mod-render-companion-planning | hermes-oro | .archive/optional-mod-render-companion-planning/SKILL.md | `.archive/` retired copy (§2.1) |
| parallel-sister-tree-edits | hermes-oro | .archive/parallel-sister-tree-edits/SKILL.md | `.archive/` retired copy (§2.1) |
| payment-webhook-hardening | hermes-oro | .archive/payment-webhook-hardening/SKILL.md | `.archive/` retired copy (§2.1) |
| performance-only-fork-boundary | hermes-oro | .archive/performance-only-fork-boundary/SKILL.md | `.archive/` retired copy (§2.1) |
| persistent-public-identifier-scheme | hermes-oro | .archive/persistent-public-identifier-scheme/SKILL.md | `.archive/` retired copy (§2.1) |
| pillow-text-on-generated-art | hermes-oro | .archive/pillow-text-on-generated-art/SKILL.md | `.archive/` retired copy (§2.1) |
| postgres-rls-multitenancy | hermes-oro | .archive/postgres-rls-multitenancy/SKILL.md | `.archive/` retired copy (§2.1) |
| procedural-motion-assets | hermes-oro | .archive/procedural-motion-assets/SKILL.md | `.archive/` retired copy (§2.1) |
| procedural-ui-motion-assets | hermes-oro | .archive/procedural-ui-motion-assets/SKILL.md | `.archive/` retired copy (§2.1) |
| production-reverse-proxy-security | hermes-oro | .archive/production-reverse-proxy-security/SKILL.md | `.archive/` retired copy (§2.1) |
| pterodactyl-crosspanel-full-migration | hermes-oro | .archive/pterodactyl-crosspanel-full-migration/SKILL.md | `.archive/` retired copy (§2.1) |
| pterodactyl-mcp-file-effectors | hermes-oro | .archive/pterodactyl-mcp-file-effectors/SKILL.md | `.archive/` retired copy (§2.1) |
| pterodactyl-permission-audits | hermes-oro | .archive/pterodactyl-permission-audits/SKILL.md | `.archive/` retired copy (§2.1) |
| public-hermes-discord-access | hermes-oro | .archive/public-hermes-discord-access/SKILL.md | `.archive/` retired copy (§2.1) |
| public-support-hermes-bot-hardening | hermes-oro | .archive/public-support-hermes-bot-hardening/SKILL.md | `.archive/` retired copy (§2.1) |
| python-debugpy | hermes-oro | .archive/python-debugpy/SKILL.md | `.archive/` retired copy (§2.1) |
| rclone-cloud-storage-attach | hermes-oro | .archive/rclone-cloud-storage-attach/SKILL.md | `.archive/` retired copy (§2.1) |
| release-version-continuity | hermes-oro | .archive/release-version-continuity/SKILL.md | `.archive/` retired copy (§2.1) |
| research-to-sql-seed | hermes-oro | .archive/research-to-sql-seed/SKILL.md | `.archive/` retired copy (§2.1) |
| simplify-code | hermes-oro | .archive/simplify-code/SKILL.md | `.archive/` retired copy (§2.1) |
| songsee | hermes-oro | .archive/songsee/SKILL.md | `.archive/` retired copy (§2.1) |
| songwriting-and-ai-music | hermes-oro | .archive/songwriting-and-ai-music/SKILL.md | `.archive/` retired copy (§2.1) |
| spike | hermes-oro | .archive/spike/SKILL.md | `.archive/` retired copy (§2.1) |
| staff-guide-embed-publishing | hermes-oro | .archive/staff-guide-embed-publishing/SKILL.md | `.archive/` retired copy (§2.1) |
| standalone-connected-control-plane | hermes-oro | .archive/standalone-connected-control-plane/SKILL.md | `.archive/` retired copy (§2.1) |
| standalone-minecraft-modpack-testing | hermes-oro | .archive/standalone-minecraft-modpack-testing/SKILL.md | `.archive/` retired copy (§2.1) |
| static-export-showcase-upgrade | hermes-oro | .archive/static-export-showcase-upgrade/SKILL.md | `.archive/` retired copy (§2.1) |
| structured-content-catalog-publishing | hermes-oro | .archive/structured-content-catalog-publishing/SKILL.md | `.archive/` retired copy (§2.1) |
| teams-meeting-pipeline | hermes-oro | .archive/teams-meeting-pipeline/SKILL.md | `.archive/` retired copy (§2.1) |
| tecton-saas-feature-patterns | hermes-oro | .archive/tecton-saas-feature-patterns/SKILL.md | `.archive/` retired copy (§2.1) |
| third-party-agent-adoption-review | hermes-oro | .archive/third-party-agent-adoption-review/SKILL.md | `.archive/` retired copy (§2.1) |
| usage-based-credit-billing | hermes-oro | .archive/usage-based-credit-billing/SKILL.md | `.archive/` retired copy (§2.1) |
| vece-server-authoritative-feature-gates | hermes-oro | .archive/vece-server-authoritative-feature-gates/SKILL.md | `.archive/` retired copy (§2.1) |
| veltbot-knowledge-ops | hermes-oro | .archive/veltbot-knowledge-ops/SKILL.md | `.archive/` retired copy (§2.1) |
| venary-admin-account-operations | hermes-oro | .archive/venary-admin-account-operations/SKILL.md | `.archive/` retired copy (§2.1) |
| venary-admin-api-keys-ops | hermes-oro | .archive/venary-admin-api-keys-ops/SKILL.md | `.archive/` retired copy (§2.1) |
| venary-admin-dashboard-analytics | hermes-oro | .archive/venary-admin-dashboard-analytics/SKILL.md | `.archive/` retired copy (§2.1) |
| vendor-price-comparison-research | hermes-oro | .archive/vendor-price-comparison-research/SKILL.md | `.archive/` retired copy (§2.1) |
| visual-pop-interactive-web-design | hermes-oro | .archive/visual-pop-interactive-web-design/SKILL.md | `.archive/` retired copy (§2.1) |
| vonix-architectury-lane-build | hermes-oro | .archive/vonix-architectury-lane-build/SKILL.md | `.archive/` retired copy (§2.1) |
| vonix-cosmetic-pet-visual-quality | hermes-oro | .archive/vonix-cosmetic-pet-visual-quality/SKILL.md | `.archive/` retired copy (§2.1) |
| vonix-fleet-mod-stage-deploy | hermes-oro | .archive/vonix-fleet-mod-stage-deploy/SKILL.md | `.archive/` retired copy (§2.1) |
| vonix-mcp-live-data-integrity | hermes-oro | .archive/vonix-mcp-live-data-integrity/SKILL.md | `.archive/` retired copy (§2.1) |
| vonix-mod-generation-fleet-stage | hermes-oro | .archive/vonix-mod-generation-fleet-stage/SKILL.md | `.archive/` retired copy (§2.1) |
| vonix-operator-dev-homes | hermes-oro | .archive/vonix-operator-dev-homes/SKILL.md | `.archive/` retired copy (§2.1) |
| web-redesign-study-and-proposal | hermes-oro | .archive/web-redesign-study-and-proposal/SKILL.md | `.archive/` retired copy (§2.1) |
| webgl-shader-frontend | hermes-oro | .archive/webgl-shader-frontend/SKILL.md | `.archive/` retired copy (§2.1) |
| youtube-content | hermes-oro | .archive/youtube-content/SKILL.md | `.archive/` retired copy (§2.1) |
| ssh-remote-access | hermes-default | .archive/ssh-remote-access/SKILL.md | `.archive/` retired copy (§2.1) |

## 8. Provenance & integrity

Raw machine-readable inventory: `docs/skills-merge/inventory.tsv` (sha256
recorded in the commit message). Source trees were enumerated read-only;
nothing under `/home/vibegonex/.hermes` was modified.

