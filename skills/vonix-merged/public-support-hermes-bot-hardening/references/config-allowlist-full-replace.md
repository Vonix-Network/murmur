# trust_gate_public.allowed_tools full-replace pitfall

Verified 2026-07-09 on VeltSupport / Nyx.

## Failure mode

Plugin `_DEFAULTS["allowed_tools"]` is a complete public set. Config loader `_set("allowed_tools")` **replaces** that set when `trust_gate_public.allowed_tools` is a non-empty list in `config.yaml`.

A partial list (e.g. only browser + mcpanel tools) **removes** `web_search`, `web_extract`, and every `vonix_*` tool. The model then:

- cannot look up servers/mods/recipes
- freestyles pack themes (“best-guess summaries based on modpack names”)
- may still call blocked tools and get silent refusals

## Fix

1. **Omit** `trust_gate_public.allowed_tools` from config so plugin defaults apply, **or**
2. Ship the **complete** public allowlist in config (must include every tool you expect to work).

Minimum public set for Vonix/Nyx:

```text
web_search, web_extract,
browser_navigate, browser_snapshot, browser_scroll,
browser_get_images, browser_console, browser_vision,
vonix_site_map, vonix_get_page_info,
vonix_mc_servers, vonix_mc_server, vonix_mc_status, vonix_mc_players, vonix_mc_mods,
vonix_mod_search, vonix_mod_info, vonix_modpack_mods,
vonix_faq_search, vonix_faq_by_category, vonix_faq_categories,
vonix_wiki_search, vonix_wiki_get,
vonix_item_search, vonix_recipe_search, vonix_where_find,
vonix_discord_channels, vonix_discord_rules
```

## Industry-grade public config knobs (2026-07-09)

```yaml
toolsets: [web, browser]
agent:
  max_turns: 28
  parallel_tool_call_guidance: true
  disabled_toolsets:
    - terminal
    - file
    - code_execution
    - memory
    - delegation
    - cronjob
    - skills
    - mcp
mcp_servers:
  mcpanel: { enabled: false }
  pterodactyl_mux: { enabled: false }
```

## Anti-guess server themes

1. Seed `mc_servers.description` from curated wiki (not invented tags).
2. `velt_mc_servers_public` must expose `description`.
3. `vonix_mc_servers` / `vonix_mc_server` return `description` + `edition` (Java/Bedrock from `is_bedrock`).
4. SOUL: forbid “best-guess” / freestyle themes; empty description → wiki/web lookup.

## Ownership after root edits

Root edits to plugins/SOUL/config break `veltsupport` boot (`Permission denied` in verify). Always:

```bash
chown -R veltsupport:veltsupport /opt/veltsupport/hermes_home
systemctl reset-failed veltsupport.service
systemctl restart veltsupport.service
```

See also `references/startup-permission-crashloop.md`.
