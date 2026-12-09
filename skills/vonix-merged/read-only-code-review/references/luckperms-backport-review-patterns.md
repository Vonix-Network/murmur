# LuckPerms-Style Backport Review Patterns

Condensed from a read-only review of a LuckPerms fork/backport. Generalize these checks to similar Java plugin/server backports.

## Storage implementations

- Confirm every `StorageImplementation` method is either implemented or safely gated before user commands call it.
- Check remote clients for `execute().body()` without `Response.isSuccessful()`; mutation calls that ignore `Response` can silently fail.
- Bulk operations are especially likely to be missing in newer storage adapters; trace from commands to `Storage.applyBulkUpdate` to implementation.

## Dependency/package wiring

- For optional runtime features, inspect both source imports and runtime provisioning:
  - Gradle scopes (`compileOnly`, `implementation`, `api`, test-only)
  - dependency registry/loader entries
  - shadow relocation rules
- A class that compiles against an optional client can still fail at runtime if the storage/messaging type is enabled and the loader never fetches/packages that client.

## Config and secret handling

- Config adapters that log resolved override values must censor more than `password`/`uri`; include `secret`, `token`, `auth`, and `key`.
- File-secret adapters may be trust-gated; use safe search snippets and adjacent code instead of dumping contents.

## Messaging

- SQL messenger polling should have indexes matching `WHERE` predicates, especially time-window cleanup and id/time filters.
- Reconnection loops should avoid log spam and close/interrupt resources cleanly.

## Placeholder/resolver APIs

- If the resolver lowercases input for matching, ensure it does not also lowercase user-supplied arguments unless the placeholder contract says arguments are case-insensitive.
- Add tests for mixed-case meta keys, permission keys, context values, group/track names, and expiry lookup arguments.
