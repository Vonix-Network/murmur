# Vendoring the GenOffice engine as a headless Node sidecar

Builds a real OOXML engine (`.docx`/`.xlsx`/`.pptx` create, edit and read) from the Apache-2.0
GenOffice source and ships it beside a Rust server. Use this when native-crate OOXML work would
cost months and the owner wants a genuinely working suite rather than a foundation.

Verified working end to end. Cost: ~56 MB tree, Node at runtime, and one install step per host.

## What is and is not reachable headless

| Capability | Headless | Note |
|---|---|---|
| `.docx` create / edit / read | yes | needs `jsdom` |
| `.xlsx` create / edit / read | yes | needs the Rust `xlsx-sidecar` |
| `.pptx` create / audit / read | yes | deck-spec JSON, 1280x720 px canvas |
| sheet formulas + cached values | yes | `=SUM(...)` writes AND computes (`1200+3400` -> `4600`) |
| **PDF export** | **no** | spawns the Electron app |
| **PNG/slide render** | **no** | same Electron dependency |

Do not promise PDF or slide preview from this engine. Say they are unavailable, or budget for
building the Electron shell.

## Build recipe

The CLI is `private: true` in `packages/cli/package.json` and is **not published to npm** —
`npm view genoffice` and `@genspark/genoffice` both 404. Build it from a source checkout.

```bash
# 1. FULL checkout. A sparse checkout strips dependencies the bundle imports and the
#    build fails with dozens of "Could not resolve @genoffice/..." errors.
git clone --depth 1 https://github.com/genspark-ai/genoffice.git
git sparse-checkout disable          # if the clone was ever sparse
cd genoffice

# 2. Install twice. The first pass resolves the tree; the second links workspace packages.
npm install --ignore-scripts
npm install --ignore-scripts

# 3. Bundle the CLI. Output is dist/genoffice.cjs, NOT a file in the package root.
cd packages/cli && node build.mjs && cd -

# 4. Build the xlsx sidecar (Rust, calamine + quick-xml).
cd apps/sheets/native/xlsx-engine
CARGO_TARGET_DIR="$PWD/target" cargo build --release
# -> target/release/xlsx-sidecar
```

`--ignore-scripts` is deliberate: it skips the Electron binary postinstall, which headless use
does not need.

## The layout trap that wastes the most time

The CLI locates its dependencies by walking **up to six directories** looking for a
`package.json` whose `"name"` is exactly `genoffice`. That anchor is what makes
`createRequire(...).resolve('jsdom')` find anything.

Symptom: `genoffice: jsdom not found (needed for Word and Markdown documents)` **while
`node_modules/jsdom` demonstrably exists** in the current directory. Installing jsdom again does
nothing; the resolver never looks at cwd.

Fix: give the vendor root a `package.json` named `genoffice`:

```json
{"name":"genoffice","private":true,"type":"module","dependencies":{"jsdom":"*","wavedrom":"*"}}
```

and keep `cli/genoffice.cjs` and `native/xlsx-sidecar` at least one level below it.

## Working layout

```
<engine-root>/
  package.json          name must be "genoffice"
  cli/genoffice.cjs     ~16 MB esbuild bundle
  native/xlsx-sidecar   ~13 MB Rust binary
  node_modules/         jsdom + wavedrom
```

Set `XLSX_SIDECAR_PATH` explicitly from the server rather than relying on ambient env — the CLI
only probes its own repo/target paths otherwise.

## Serving it from Rust

- Invoke with `std::process::Command`, **argv only** — never interpolate a filename into a shell
  string.
- Drain stdout and stderr on separate threads. A child that fills a pipe buffer hangs exactly
  like a slow conversion.
- Bound wall time and concurrency; a slot that cannot be acquired should refuse with a typed
  `engine_busy` rather than park past the deadline.
- **Never trust the exit code.** A produced file must exist, be a plausible size, start with
  `PK\x03\x04`, contain `[Content_Types].xml`, and declare its format's main part. A zero exit
  with a bad package is `engine_invalid_output`.
- Derive the client-facing download name from the document title; never leak the work-dir path.
- No engine configured -> typed `engine_unavailable` naming the env var to set. Never a fake
  success.

## Op syntax gotchas

- Sheet ops are **snake_case** and use `address`, not `a1`:
  `{"op":"set_cell","sheet":"in","address":"D1","value":"Total"}`,
  `{"op":"set_formula","sheet":"in","address":"D2","formula":"=SUM(B2:B3)"}`.
  A wrong shape answers `unknown_op` with a `did you mean` suggestion — read it instead of guessing.
- Slide elements are `{"type":"text","paragraphs":[{"runs":[{"text":...}]}]}` — a bare
  `text`/`fontSize` element is silently dropped and the page reports "no valid elements".
- `--ops -` reads stdin; passing a JSON literal as the path yields `file_not_found` with the
  JSON echoed, which is easy to misread as an engine failure.

## Deployment prerequisite

The engine needs Node and a PATH that can see it. A systemd unit inherits neither the owner's
shell PATH nor an interactive profile, so office features return `engine_unavailable` after a
perfectly good deploy. Add to the unit:

```
Environment=PATH=/path/to/node/bin:/usr/local/bin:/usr/bin:/bin
Environment=ZEON_OFFICE_ENGINE=/path/to/engine-root
Environment=ZEON_OFFICE_NODE=/path/to/node
```

Prove the engine runs under a stripped environment before deploying:

```bash
env -i HOME=$HOME PATH=/usr/bin:/bin XLSX_SIDECAR_PATH=$PWD/native/xlsx-sidecar \
  <node> cli/genoffice.cjs --version
```

A version banner under `env -i` is the gate; running it from your own shell is not.
