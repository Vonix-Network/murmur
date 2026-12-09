# Minimal local plugin walkthrough

Source: `docs/guides/create-plugin.md` in `agent0ai/agent-zero`.

## Example boundary

The official example is `unread_dot`, a local-only Web UI plugin that shows activity on a non-selected chat. It intentionally has:

- no server endpoint;
- no tool;
- no package installation;
- no network calls;
- one browser `localStorage` key.

Use this shape to learn the plugin lifecycle without accidentally testing every plugin feature at once.

## Filesystem shape

```text
/a0/usr/plugins/unread_dot/
├── plugin.yaml
├── README.md
├── extensions/
│   └── webui/
│       ├── apply_snapshot_before/
│       │   └── track-unread.js
│       └── initFw_end/
│           └── bootstrap-unread-dot.js
└── webui/
    ├── unread-dot.css
    └── unread-dot-store.js
```

Example manifest fields:

```yaml
name: unread_dot
title: Unread Dot
description: Shows a pulsing dot beside chats that received new activity while you were elsewhere.
version: 1.0.0
settings_sections: []
per_project_config: false
per_agent_config: false
```

Treat extension directories as an example. Confirm lifecycle hooks in the current source before building a production plugin.

## Build procedure

1. Start a new chat and specify the plugin name, exact location, visible behavior, and boundaries.
2. Tell Agent Zero to keep it local-only, dependency-free, backend-free, and network-free when that is the intended test.
3. If the plugin already exists, improve it instead of creating a duplicate.
4. Restart Agent Zero after creation or changes so the Web UI extension list is rebuilt.
5. Test with a fresh chat, switch to a second chat, let the first receive activity, and confirm the indicator appears and clears when revisited.
6. Run the `a0-review-plugin` skill and record phase-by-phase `PASS/WARN/FAIL`.

## Review interpretation

The source example is locally ready but not automatically publication-ready. A missing `LICENSE`, duplicate community functionality, unclear signal semantics, or incomplete review blocks a new community submission.

## Change discipline

After the minimal version works, change one thing at a time. Keep the plugin's visible behavior, dependency boundary, storage behavior, and removal path explicit.
