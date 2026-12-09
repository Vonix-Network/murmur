# G0I image generation — verified ground truth (2026-06)

Hermes `image_gen` and the custom LLM provider both point at the **G0I
OpenAI-compatible endpoint** `https://api.g0i.ai/v1` (same API key as
`custom_providers[0]`).

Read the key WITHOUT leaking it to the transcript/upstream:

```bash
python3 -c "import yaml;c=yaml.safe_load(open('/root/.hermes/config.yaml'));cps=c.get('custom_providers',[]);print(next((p['api_key'] for p in cps if p.get('api_key')),''))"
```

## What actually works (probed, not advertised)

G0I's model roster shifts — re-probe before assuming anything. Snapshot of
verified behavior:

| Date | Model id | `/v1/images/generations` returns 200? | URL fetchable? | Notes |
|---|---|---|---|---|
| 2026-06 | `sdxl-turbo-v3` | ✅ | (previously OK via URL) | backend = PollinationsImage |
| 2026-07 | `sdxl-turbo-v3` | ✅ | ❌ | URL persistence broken (see next section) |
| 2026-07 | `nanobanana` | ✅ | ❌ | new model in roster; same URL 404 |
| 2026-07 | `gpt-image-2` | ✅ | ❌ | same URL 404 |
| 2026-06/07 | `gpt-image-2-high` | ❌ 404 "Model not found" | — | phantom despite being the Hermes `image_gen.model` default |
| 2026-06/07 | `gemini-3.1-flash-image` | ❌ 500 | — | listed, backend broken |

**Repoint `image_gen.model`** off the phantom `gpt-image-2-high`:
```bash
hermes config set image_gen.model sdxl-turbo-v3
```

## Critical quirks

1. **The returned URL is systematically broken** (confirmed still broken
   2026-07-03 across `sdxl-turbo-v3`, `nanobanana`, `gpt-image-2`). Every
   successful 200 returns `data[0].url = /api/generated/<hash>.jpg`, but
   that path **404s on every base host** with or without the bearer token.
   Do NOT rely on it. Instead request `"response_format":"b64_json"` and
   decode `data[0].b64_json`:

   ```python
   import json, base64
   d = json.load(open('/tmp/resp.json'))
   open('out.png','wb').write(base64.b64decode(d['data'][0]['b64_json']))
   ```

2. **SDXL-Turbo cannot render legible text.** It is a fast/low-step diffusion
   model — any prompt asking for a wordmark/logo with letters comes out
   garbled/misspelled. For logos with text, generate only the *background /
   material* with SDXL and composite crisp Pillow-rendered text on top. See the
   `pillow-text-on-generated-art` skill (creative category) for the full
   deterministic pattern, including a re-runnable probe script.

## Minimal working call

```bash
B=https://api.g0i.ai/v1
curl -s -m 90 --oauth2-bearer "$G0I_TOK" "$B/images/generations" \
  -H "Content-Type: application/json" \
  -d '{"model":"sdxl-turbo-v3","prompt":"a red circle on white","size":"1024x1024","response_format":"b64_json"}' \
  -o /tmp/resp.json
```

Re-probe before assuming anything changed — G0I's model roster shifts.

## Routing `image_generate` through G0I (Hermes tool config)

The Hermes `image_generate` tool cannot use G0I today. Two blockers:

1. **`image_gen.provider: openai-codex`** (the shipped default) requires the
   Codex OAuth device-code flow. Trying it headless returns
   `"No Codex/ChatGPT OAuth credentials available. Run 'hermes auth codex'..."`
   — the interactive login has to happen from the operator's shell.
2. **`image_gen.provider: custom`** with G0I `base_url` + `api_key` set in
   `~/.hermes/config.yaml` fails at runtime with
   `"image_gen.provider='custom' is set but no plugin registered that name"`.
   The `image_gen` toolset does NOT accept raw custom OpenAI-shape endpoints
   — it requires one of the bundled plugins (`fal`, `krea`, `openai`,
   `openai-codex`). Adding G0I would need either a new plugin OR routing
   through one of the existing ones.

**Practical fallback** while `image_generate` is blocked: call G0I directly
with `curl` / `execute_code` and write the b64 result into
`/var/www/VonixNetworkHome-v13-work/public/assets/<name>.png`. The Astro
`<picture>` slot pattern (see `vonix-home-site-build-pipeline.md`) picks it
up on the next build with zero code change.

**Do NOT edit `image_gen` config back and forth without an announcement** —
leave it at `openai-codex` / `gpt-image-2-high` (the pre-experiment state)
even though the model is phantom, so operator-side `hermes auth codex`
work isn't disrupted.
