# Hermes startup skill preload review pattern

## Purpose

Use this reference when reviewing a Hermes gateway change that selects and injects skills at the start of a new conversation to improve provider-cache continuity, enforce planning, or improve Discord presentation.

## Required path checks

1. **Selection:** the first request is matched against the compact resident catalog; selection is deterministic, bounded, and does not require a second LLM call.
2. **Platform baseline:** Discord receives the narrow baseline UX bundle (`discord-formatting` and `discord-rich-messaging`) even when explicit channel-bound skills are present.
3. **Deduplication:** explicit and adaptive selections are merged without duplicate bodies and remain within the cap.
4. **Clean persistence:** preserve the original inbound text before injection. Deriving `persist_user_message` after mutating the event can silently persist skill instructions as if they were user-authored and replay them on later turns.
5. **Ephemeral placement:** skill bodies and the compact session-start contract belong in API-only or pinned ephemeral context, not transcript history.
6. **Cache stability:** startup material is pinned once for the conversation. Later turns must use the pinned context renderer and must not append the same payload again. If selection runs after the initial base-context pin, explicitly replace/update that first-turn pin with the composed context; otherwise turn one and turn two can silently diverge.
7. **Pin lifecycle:** keep startup material in a dedicated conversation-scoped field, compose it on every legitimate pin miss, clear it at conversation boundaries, and preserve it across agent-cache eviction. Test context-key invalidation and eviction independently; a test that sets startup material only after an existing pin is not a valid production-sequence test unless the pin is deliberately refreshed.
8. **Availability and canonical deduplication:** derive adaptive candidates from the effective catalog (including disabled/unavailable filtering), re-check canonical loaded names, and subtract explicit auto-loaded names before loading bodies. The adaptive path should be the sole owner of the Discord baseline so explicit channel bindings cannot cause duplicate bodies.
9. **Planning contract:** the new-session guidance should require careful planning for multi-step or consequential work, while allowing short direct answers to remain concise.
10. **Discord output contract:** responses should be readable in chat and separate outcome, evidence, blockers, and owner actions when reporting operational work.

## Minimum regression matrix

- Matching request selects the relevant skill under the fixed cap.
- Nonmatching request does not load the full catalog.
- Empty Discord first message still receives the Discord UX baseline.
- Discord plus an explicit skill preserves baseline ordering and deduplicates.
- Original message remains clean after gateway preprocessing.
- First-turn startup payload is pinned; second turn does not reinject it or change the cached system-prefix bytes.
- Production ordering is covered: base context is pinned, startup selection runs, and the first-turn pin is updated to the composed value before the next turn.
- Context-key invalidation and agent-cache eviction both retain startup material exactly once.
- Conversation reset clears the startup payload and pin.
- The Discord baseline is available, ordered, canonical-name deduplicated, and excluded from adaptive candidates when already explicitly loaded.

## Failure patterns to reject

- **Double baseline loading:** if explicit `auto_skill` handling prepends the Discord baseline and the adaptive selector prepends it again, the same skill bodies can be loaded twice. Merge explicit and adaptive names once, deduplicate by canonical skill name, then apply the cap before loading bodies. Do not assume a fixed bundle is harmless merely because the selector itself deduplicates.
- **Pin orphaning on legitimate invalidation:** appending startup material to the current prompt tuple is insufficient if a later context-key miss or agent-cache eviction re-renders/replaces the base ephemeral prompt. Store startup payload separately in conversation-scoped state, or include it in the canonical pin renderer/key so every legitimate re-render composes it exactly once. Test rename, `/sethome`, configuration changes, cache eviction, and reset boundaries.
- **Selector-only confidence:** passing selector tests does not prove gateway activation, clean persistence, exact-once loading, or pin survival.

## Evidence boundary

Selector unit tests prove only selection. Gateway activation, persistence cleanliness, pin lifecycle, duplicate suppression, and cache stability require path-level tests or an independent read-only review of the candidate. Passing tests do not authorize service restart, deployment, or publication.
