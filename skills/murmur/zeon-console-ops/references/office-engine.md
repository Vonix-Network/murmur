# Zeon office engine (OOXML import/export)

The suite's own authoring/store path is engine-free and always works. Only
**OOXML file conversion** shells out to an external engine.

## Where it lives

- Engine: `/home/vibegonex/.zeon/office-engine` (~56 MB)
  - `cli/genoffice.cjs` (~16 MB)
  - `native/xlsx-sidecar` (~13 MB)
- Node: `/home/vibegonex/.hermes/tools/node-26.12.1-linux-x64/bin/node`
- Both are set by `zeon-console.service`:
  `Environment=ZEON_OFFICE_ENGINE=/home/vibegonex/.zeon/office-engine`
  `Environment=ZEON_OFFICE_NODE=…/node-26.12.1-linux-x64/bin/node`

It is **deliberately not in the repository** and must not be vendored (licensing:
`genspark-ai/genoffice` is a design reference only).

## Gates

- `cargo test -p zeon-server --test office_engine_gate` → the refusal path only.
- Add `-- --ignored` **with the env vars exported** to run the real round-trips
  (10 tests). Without the env vars the ignored ones simply do not run — a skip is
  not evidence, so always export both before believing a green summary.
- Live proof: `POST /api/docs/import` then
  `GET /api/docs/{name}/export?format=docx` and check the bytes are `PK\x03\x04`
  with `[Content_Types].xml` present.

## Auth

`/home/vibegonex/.zeon/token.env` holds **`ZEON_SERVER_TOKEN`** (48 chars) — not
`ZEON_TOKEN`. Source the file and read that exact name. The service answers on
`192.168.0.78:18443` only; `127.0.0.1:18443` refuses, which looks like a dead
service but is not.
