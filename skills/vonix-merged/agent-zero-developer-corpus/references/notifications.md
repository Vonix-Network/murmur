# Notification system

Source: `docs/developer/notifications.md` in `agent0ai/agent-zero`.

## Backend API

Python code imports:

```python
from helpers.notification import AgentNotification
```

The documented helper methods are:

- `AgentNotification.info(message, title=None, detail=None, display_time=3, group=None)`
- `AgentNotification.success(message, title=None, detail=None, display_time=3, group=None)`
- `AgentNotification.warning(message, title=None, detail=None, display_time=3, group=None)`
- `AgentNotification.error(message, title=None, detail=None, display_time=3, group=None)`
- `AgentNotification.progress(message, title=None, detail=None, display_time=3, group=None)`

The source documents `message` as required; `title`, HTML `detail`, toast duration, and `group` are optional.

## Frontend API

Alpine.js components use the notification store:

- `$store.notificationStore.info(message, title, detail, display_time, group)`
- `$store.notificationStore.success(message, title, detail, display_time, group)`
- `$store.notificationStore.warning(message, title, detail, display_time, group)`
- `$store.notificationStore.error(message, title, detail, display_time, group)`
- `$store.notificationStore.frontendInfo(message, title)`
- `$store.notificationStore.frontendWarning(message, title)`
- `$store.notificationStore.frontendError(message, title)`

Global fallback functions are available for frontend-only callers:

- `toastFrontendInfo(message, title)`
- `toastFrontendWarning(message, title)`
- `toastFrontendError(message, title)`

## Group semantics

A group identifier makes the newest notification replace the previous notification in that group. Use groups for progress or status streams such as `backup-status`, `download-status`, or `network`; do not create a new group for every event if only the latest state matters.

## Backend synchronization

- When connected, frontend notifications sync to the backend and become persistent/history-visible.
- When disconnected, frontend notifications degrade to temporary frontend-only toasts.
- The fallback is designed to keep user feedback visible while the backend is unavailable.

## User-visible behavior

- Toasts appear at the bottom-right.
- History is available from the bell icon.
- Toasts auto-dismiss after `display_time`.
- Types communicate intent: info, success, warning, error, progress.

## Implementation checklist

1. Choose the type that matches the state, not merely the happy path.
2. Use a clear title for user-facing context.
3. Use `detail` only for safe HTML that cannot expose protected data.
4. Use a stable group for progress/reconnect state.
5. Exercise backend-connected and backend-disconnected behavior.
6. Verify toast, history, replacement, and auto-dismiss behavior separately.

Do not treat a visible toast as proof that the underlying operation succeeded; emit success only after the operation's own gate passes.
