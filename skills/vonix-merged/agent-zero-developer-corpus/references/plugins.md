# Plugin design and publication boundary

Sources: `docs/developer/plugins.md` and `docs/guides/create-plugin.md` in `agent0ai/agent-zero`.

## Prefer a plugin when

- The change is a small user-facing feature.
- It should be easy to test, disable, remove, and explain.
- It belongs independently under `/a0/usr/plugins/<plugin_name>/`.
- It does not require changing core lifecycle behavior, prompt construction, or framework-owned state.

Use an extension only when the extension decision rules in `references/extensions.md` apply.

## Minimum local shape

```text
/a0/usr/plugins/<plugin_name>/
├── plugin.yaml
├── README.md
└── webui/
```

A minimal manifest uses:

```yaml
name: my_plugin
title: My Plugin
description: A short sentence that explains what it does.
version: 1.0.0
```

A local plugin may add `extensions/` and Web UI assets, but keep the first version small and visible.

## First-plugin pattern

The official example `unread_dot` is deliberately local-only:

- one visible Web UI behavior;
- no server endpoint;
- no tool;
- no package installation;
- no network calls;
- one browser `localStorage` key.

Its example layout uses `extensions/webui/` lifecycle directories and `webui/` assets. Treat those paths as example structure, not a universal lifecycle contract; inspect current source for exact extension points.

## Build and review sequence

1. Define the plugin name, exact location, visible behavior, and explicit boundaries.
2. Ask Agent Zero to keep the first version minimal and avoid duplicate creation.
3. Restart Agent Zero after creating or changing a plugin so the Web UI extension list is rebuilt.
4. Exercise the visible behavior in a fresh chat and a second chat or state where applicable.
5. Run the `a0-review-plugin` skill and record `PASS`, `WARN`, or `FAIL` by phase.
6. Keep local-demo readiness separate from community-publication readiness.

## Publication checklist

Before community publication, use a dedicated public repository and include:

- `plugin.yaml`;
- `README.md`;
- `LICENSE`;
- a clear explanation of what changes and how to remove it;
- no secrets, machine-specific paths, or private artifacts;
- a reason the plugin is distinct from existing indexed plugins.

Submit the current index entry according to the `agent0ai/a0-plugins` repository. Do not infer current index rules from this reference.

## Review gates

- **Manifest:** valid, named, and settings are intentionally scoped.
- **Structure:** expected files exist; publication license is present when required.
- **Code patterns:** dependencies, subprocesses, network calls, and state access are explicit.
- **Security/index:** no secrets or unexpected outbound behavior; check for duplicate community functionality.

A local demo can be ready while a community submission remains blocked by missing license, unclear differentiation, or incomplete review evidence.
