---
name: x-twitter-scraper
description: >-
  Provides X/Twitter data workflows via Xquik and the xurl CLI: post search, profile tweets,
  followers, account monitors, webhook events, MCP access, SDK guidance, extraction output,
  and authorization handling.
license: MIT
author: kriptoburak + xdevplatform + openclaw + Hermes Agent
version: 0.1.0
category: data
tags:
  - Community
  - X
  - Twitter
  - MCP
  - social-media
  - xurl
  - official-api
---
<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/x-twitter-scraper (README.md, SKILL.md) + hermes-oro:social-media/xurl (SKILL.md, references/command-reference.md, references/installation-and-setup.md, references/workflows-and-troubleshooting.md); seam: union description in frontmatter plus one transition line before each surface section ("Choose the Xquik surface..." / "Choose the xurl surface...") and the closing "Surface selection" bridge; deletions: the README's "# X Twitter Scraper" install/what-it-does/permissions/example sections were folded into the SKILL.md's equivalent sections as fewer duplicate headings (README install command kept once under "Install"); no credentials present; no source conflict -->


# X Twitter Scraper

This skill covers two X/Twitter surfaces. Use it when a user needs X/Twitter
data workflows through Xquik's public REST API, MCP server, webhooks, SDKs, or
implementation guidance, or when a user needs read, search, draft, post, reply,
DM, media, and account operations through the installed `xurl` CLI.


## Example Usage

Ask ZeroClaw:

```text
Use Xquik to plan a workflow that watches an X account and sends webhook events.
```

The skill will identify the data shape, choose the public Xquik surface, verify
the docs, and describe the implementation path without exposing API keys.

---


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/install.md` — Install: ```bash
- `references/what-this-skill-does.md` — What This Skill Does: Selects the right Xquik surface for search, profile tweets, followers,
- `references/permissions.md` — Permissions: `web_fetch`: read public Xquik docs and repository pages.
- `references/xquik-surface.md` — Xquik Surface: Choose the Xquik surface when planning or integrating X/Twitter data access
- `references/xurl--x-twitter-api-via-the-official-cli.md` — xurl — X (Twitter) API via the Official CLI: Choose the xurl surface when the task needs X/Twitter read, search, draft,
- `references/surface-selection.md` — Surface selection: Both surfaces keep live requests blocked until the user configures credentials
