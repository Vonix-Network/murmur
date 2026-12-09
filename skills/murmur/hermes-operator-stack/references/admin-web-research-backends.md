# Admin web research backends

Use on **System Hermes Admin** (`/root/.hermes`) when `web_search` or `web_extract` fails. This is config + plugin restore, not a Tecton change.

## Independent capabilities

| Tool | What it needs | Keyless option on this host |
|---|---|---|
| `web_search` | a search provider | `ddgs` (`pip install ddgs` into the Hermes venv) |
| `web_extract` | a provider with `supports_extract()` | user plugin `web/http_extract` (`http-extract`) |

`ddgs`, `searxng`, and `brave-free` are search-only. Setting `web.search_backend: ddgs` does not restore extract.

Paid extract backends (Firecrawl, Tavily, Exa, Parallel) need a key or Nous Portal. Check **presence only** of `FIRECRAWL_API_KEY`, `FIRECRAWL_API_URL`, `TAVILY_API_KEY`, `EXA_API_KEY`, `PARALLEL_API_KEY`. Never print values.

## Restore sequence

1. `hermes config get web` — read `backend`, `search_backend`, `extract_backend`, `use_gateway`.
2. IF search is down and no search key exists, THEN install `ddgs` in `/usr/local/lib/hermes-agent/venv` and `hermes config set web.search_backend ddgs`.
3. IF extract is down and no extract key exists, THEN enable the user plugin and set extract onto it:

```text
hermes plugins enable web/http_extract --no-allow-tool-override
hermes config set web.extract_backend http-extract
hermes config set web.backend ddgs
hermes config set web.use_gateway false
```

Plugin path: `/root/.hermes/plugins/web/http_extract/`
Manifest name: `web-http-extract`
Registry name: `http-extract`

4. Prove in a **fresh Hermes-venv process** that force-discovers plugins, then calls `web_extract_tool`. Disk config is not enough.
5. IF that fresh process returns page text but this Discord `web_extract` still says Firecrawl is unconfigured, THEN the running gateway is stale. Ask the owner to reload the gateway from outside this process. Do not run `hermes gateway restart` from inside the gateway.

## Fresh-process proof shape

Use `/usr/local/lib/hermes-agent/venv/bin/python3`, insert `/usr/local/lib/hermes-agent` on `sys.path`, call `_ensure_plugins_discovered(force=True)`, then `web_extract_tool(["https://example.com"])`. Expect title `Example Domain` and non-empty content.

`hermes plugins doctor web/http_extract` proves manifest/import/register. It does not prove this live Discord session has the provider.

## Limits

- Local HTTP extract fetches public HTML/text. It does not convert PDFs.
- Explicit public JS/PDF: `jina_extract` (never automatic fallback; URL is sent to `r.jina.ai`).
- Both paths must honor `is_safe_url` and `check_website_access`. Private/localhost/signed URLs are STOP.
- Do not set `web.backend: firecrawl` as a shared fallback when no Firecrawl key exists; extract will fail closed on the Firecrawl help text.
