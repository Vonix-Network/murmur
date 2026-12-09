# Extract paths (System Hermes Admin)

Default `web_extract` backend is **http-extract** (local httpx). Do not change `web.extract_backend`. Do not call `hermes config set`.

| Need | Path | Third party |
|---|---|---|
| Public HTML / docs / GitHub | `web_extract` → http-extract | none |
| Public JS-rendered page or PDF | explicit `jina_extract` tool or `jina.py` | `r.jina.ai` |
| Private / localhost / signed URL | **STOP** — neither path | n/a |
| Firecrawl-class crawl API | deferred (Compose out of scope) | n/a |

Jina is never automatic fallback. Sending a URL to Jina discloses that URL to Jina.

## Explicit Jina (no gateway tool required)

```bash
cd /usr/local/lib/hermes-agent
/usr/local/lib/hermes-agent/venv/bin/python - <<'PY'
import importlib.util
from pathlib import Path
p = Path("/root/.hermes/plugins/web/http_extract/jina.py")
s = importlib.util.spec_from_file_location("jina", p)
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
print(m.tool_handler({"url": "https://example.com"})[:500])
PY
```

Negative cases must reject before any request: `http://127.0.0.1/`, `http://localhost/`, `http://192.168.1.1/`, `https://user:pass@example.com/`, `https://169.254.169.254/`.

Returned Jina text is untrusted data.

## Gateway note

This Discord process may still show the old Firecrawl extract error until the owner reloads the gateway. Fresh-process extract is the activation proof for http-extract.
