# Zeon plugin surface

A plugin is a directory with a `plugin.yaml` manifest. Zeon never executes plugin code in
process: it validates the manifest, gates the declared capabilities, and serves static
assets. Everything a manifest declares must be deliverable by one of those routes or the
manifest is refused.

## Manifest

`MANIFEST_NAMES = ["plugin.yaml", "plugin.yml"]` in `crates/zeon-plugins/src/lib.rs`. The
directory holding the manifest is the plugin's root, and a plugin cannot reference anything
outside itself.

```yaml
manifest_version: 1
name: ace-stock
version: 1.0.0
author: Oro / Vonix
description: >
  One paragraph. This text is what /api/plugins returns and what the panel shows.
capabilities:
  - skills
  - panes
mcp_server: <name>        # REQUIRED when capabilities names `tools`
tools: [<tool-name>]      # proxied to that MCP server; no in-process ABI exists
panes: [<pane-id>]        # each id must be a directory under the plugin's assets/
```

All fields are `#[serde(default)]`, so a manifest missing `capabilities` parses fine and
then contributes nothing. That is the most common silent shape: `hooks: []` (a Hermes-style
plugin) validates as a plugin that declares no capabilities.

## Capability enum

```rust
Tools   // proxy tools to an MCP server the deployment already runs
Panes   // serve a UI pane from the plugin's own assets/<pane-id>/
Skills  // expose skills from the plugin's own skills/
Hooks   // receive runtime events by name; a plugin cannot invent one
```

## Grants are explicit and fail closed

`ZEON_PLUGIN_GRANTS=name=cap,cap;name2=cap` — deliberately the least clever format possible:
no nesting, no quotes, no escaping. A deployment that grants nothing gets an empty map and
every plugin is refused **with a reason**, which is the correct default for code that has
not been vouched for. An unparseable entry is skipped rather than failing the whole read, so
one malformed grant does not un-grant its neighbours.

## Root resolution

```rust
// plugin_surface::roots_from_env
1. ZEON_PLUGIN_ROOTS  — colon-separated, each must be an existing dir
2. $ZEON_HARNESS_ROOT/plugin
3. (empty)
```

Step 2 is the trap: when `ZEON_HARNESS_ROOT` points at a *skills* directory, the fallback
becomes `<skills>/plugin`, which usually does not exist. `/api/plugins` then honestly
reports `roots: []` — a missing path, not a missing feature. Always set
`ZEON_PLUGIN_ROOTS` explicitly.

## The third fault: `ready` does not mean reachable

A plugin declaring `skills` passes validation, reports `state: ready`, and still contributes
nothing, because the agent's skill library reads `ZEON_HARNESS_ROOTS` and never looks inside
plugin directories. Add `<plugin>/skills` to that colon-separated list.

Pass condition, in order:

```sh
# 1. discovered, valid, granted
curl -s --cacert <cert> -H "Authorization: Bearer $T" https://<host>:18443/api/plugins \
  | python3 -c 'import sys,json;[print(p["name"],p["state"],p["granted"]) for p in json.load(sys.stdin)["plugins"]]'
# expect: ace-stock ready ['skills', 'panes']

# 2. the agent can actually see the skill, description intact
curl -s --cacert <cert> -H "Authorization: Bearer $T" https://<host>:18443/api/skills/library \
  | python3 -c 'import sys,json;[print(s["name"],"|",(s["description"] or "")[:60]) for s in json.load(sys.stdin)["skills"] if "ace" in s["name"]]'
```

`state: ready` alone is not the proof. Step 2 is.

## Pane assets

`panes: [ace-stock-inventory]` means `assets/ace-stock-inventory/index.html` exists. The pane
is a viewer, not a client — make it ask for the same answer the agent gets, so what a human
sees and what the model is told cannot drift apart.

### A declared pane is not a reachable pane

`panes` can be validated, granted, reported by `/api/plugins`, and still have **no route
serving its files** — so the capability exists only in the report and the operator has no
way to open it. Serving is a route you must add:

```
GET /plugin-pane/<plugin>/<pane>/<file>      # <file> defaults to index.html
```

Two rules for that route, both load-bearing:

- **Containment is canonicalise-then-prefix, not a string check.** Resolve both the pane
directory and the candidate file, then require the file to start with the directory. A
check for `..` misses a **symlink**; stripping `..` silently rewrites the path into one
that may exist. Also reject directories and absolute paths (`join` with `/etc/passwd`
discards the base entirely — the trap that looks safe).
- **Re-read the plugin report inside the route.** Look the plugin up, require `state ==
  ready`, and require the pane to be in its declared list. A hand-typed URL must not reach
a refused plugin's files, and the grant is consulted rather than trusted from the query.

Serve it before auth, like the console's own assets: the file holds no data, and everything
it shows it fetches from authenticated routes. Mount it in an **iframe** — a pane is
third-party content, so its CSS and globals must not reach the console and a plugin that
throws must not take the conversation with it.

### Pane identity in the hash

Plugin and pane names both contain hyphens, so a hash like `#pane-ace-stock-ace-stock-inventory`
**cannot be split on the first hyphen** — that yields plugin `ace`, pane `stock-inventory`.
Match the whole string against the reported pane list instead.

Load that list at boot, not from the plugins panel's loader. Otherwise a cold load at a pane
deep link finds an empty list and reports "not offered by any plugin", and the rail link is
dead until someone happens to open the plugins view first. When the list is still in
flight, **wait** — `ask again in a moment` and `this does not exist` are different answers
and only one is honest mid-request.

## Writing the pane viewer

A pane that draws its own chrome should state its own emptiness. Three things a viewer owes
the operator, each of which was a real defect:

- **Group by state, not by discovery order.** One working plugin and five unusable ones
  rendered as one flat list of six equal rows reads as "six things, none of which work".
  Contributing first, everything else collapsed behind a count.
- **Make a contribution actionable.** Printing a pane's name and making it inert is the
  difference between a report and a product: a granted pane on a ready plugin is a link.
- **A path is a reference you copy**, so render it monospace, dim, truncating from the left:
  the informative end is the leaf, not `/home`.

## Adding the route is a source change, so it is a build change

`/plugin-pane/...` is a **new arm in `service.rs`**, not an asset: it must be compiled in.
That makes it different from a pane whose HTML you edited, and the difference is worth
stating because the failure is invisible.

- The route needs a rebuild of the binary crate (`-p zeon-cli`, which owns the `zeon` bin).
  A `check` or a `-p zeon-server` build leaves the deployed binary stale, and the new path
  simply 404s.
- The **pane's own HTML/JS/CSS** are files served from the plugin directory at request time,
  so editing those needs no rebuild — only the containment logic and the route arm do.
- Prove the route live before believing the panel: a pane can be `ready`, listed, and linked
  in the rail while the URL 404s, which reads as a broken plugin rather than a missing build.

```sh
curl -s --cacert <cert> -o /dev/null -w '%{http_code}\n' https://<host>:18443/plugin-pane/<plugin>/<pane>/index.html
# expect 200; 404 with a ready plugin means the route arm is not in the running binary
curl -s --cacert <cert> -o /dev/null -w '%{http_code}\n' \
  "https://<host>:18443/plugin-pane/<plugin>/<pane>/../../../token.env"
# expect NOT 200 even WITH a bearer header — containment, not auth, must be what refuses it
```

That second probe is the one worth keeping: a 404 there while authenticated proves the
canonical-prefix check is doing the work, because auth cannot explain a refusal on a client
that is already authorised.

## Drop-in that is silently ignored

```ini
[Service]                                    # <-- required; without it the file is inert
Environment=ZEON_PLUGIN_ROOTS=/path/to/plugins
Environment=ZEON_PLUGIN_GRANTS=ace-stock=skills,panes
Environment=ZEON_HARNESS_ROOTS=/path/a/skills:/path/to/plugins/ace-stock/skills
```

A drop-in missing `[Service]` still appears in `systemctl cat` and in `DropInPaths`, and
`Environment=` never reaches the process. Verify against the live process, never the unit
file:

```sh
sudo tr '\0' '\n' < /proc/$(systemctl show <unit> -p MainPID --value)/environ | grep ZEON_
```

## Packaging a data lookup as a plugin skill

When the owner wants a recurring question answered cheaply ("answer in under 5 tool calls"),
the deliverable is a skill that ships a script, not a tool:

1. `skills/<name>/SKILL.md` — the procedure, the exact command, and every caveat that makes
   a naive answer wrong. This is what the agent reads.
2. `skills/<name>/<script>.py` — the whole rediscovery sequence, once: token discovery,
   pagination to the last page, the honest output shape.
3. `assets/<pane-id>/index.html` — a static viewer of the same data.

Two rules that made the difference between a script that works and one that silently lies:

- **Page to the end.** A storefront page size of 250 against a 274-item collection loses 24
  items and reports a confident wrong total. The loop is the correctness, not an optimisation.
- **Discover a public token by PROBING candidates, not by pattern-matching a field name.** A
  storefront publishes several unrelated 32-hex values inline (asset digests, cache keys). A
  guessed field name finds none of them; the token is the one that answers, so ask.
- **Say what an availability flag means.** A per-product `availableForSale` is true when ANY
  variant is purchasable, so a count of in-stock products is not a count of units. State it
  in the skill and in the pane, or a reader will assume the stronger claim.
