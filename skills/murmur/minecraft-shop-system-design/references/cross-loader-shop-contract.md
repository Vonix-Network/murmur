# Cross-loader shop contract

## Provenance

Design lessons distilled from the historical session `@session:default/20260817_071735_5801ce84` (Vonix Shop / OpenPAC). This is reusable design guidance, not proof that any implementation is complete.

## Supported-cell record

Create one row per requested cell:

| Field | Example shape |
|---|---|
| Minecraft | `1.18.2`, `1.19.2`, `1.20.1`, `1.21.1` |
| Loader | Forge, Fabric, NeoForge |
| Loader version | exact version |
| Mappings | exact family/version |
| Java | exact major |
| Build | wrapper/plugin versions |
| Claim adapter | exact mod/API or `none` |
| Status | supported / adapter-required / not-target / unknown |

Do not use a nearby cell as a substitute. Forge 1.20.1, Fabric 1.20.1, and NeoForge 1.21.1 are separate binary cells.

## Domain model

Keep these rules in loader-neutral code:

- `ShopId`, owner, shop type, currency, item predicate, unit price, quantity, stock, refund policy, and audit identity.
- A purchase is a bounded transaction: authorize → validate request → reserve stock → debit currency → deliver item → commit ledger/audit.
- If a later step fails, restore confirmed earlier state or write a durable reconciliation record. Never report full success after a partial effect.
- Use saturating arithmetic for balances, quantities, and ledgers. Reject negative, non-finite, overflowed, or impossible persisted values.
- Validate item identity, count, components/NBT, metadata, and server-side recipe/economy rules. Do not trust a client-provided display name or price.
- Menus and signs are views. Re-check shop identity, distance, dimension, permissions, container state, and stock when the action arrives.

## Physical shop binding

For sign/chest shops, bind the shop to:

```text
game identity + world/dimension + block position + expected block type
+ owner/permission policy + shop record version
```

Reject a moved, replaced, unloaded, wrong-dimension, missing, or stale container. Revalidate inventory capacity before delivery. If partial stock removal or partial item delivery occurs, reconcile it explicitly.

## Feature order

1. Command/server shops: easiest to test and safest for the first vertical slice.
2. Sign shops: add a presentation adapter over the same domain transaction.
3. Chest shops: add physical binding and container race tests.
4. Spawn shops: use pre-placed protected blocks or a narrow claim adapter.
5. OpenPAC/claim integration: implement only against an exact API version and only for named shop blocks/actions.

A blanket “ignore all claims” path is not an acceptable fallback.

## OpenPAC decision

IF the exact OpenPAC version/API is not pinned, THEN do not implement or promise a bypass. Use one of:

- server/command shops;
- protected pre-placed shop blocks;
- a narrow adapter whose source and runtime evidence prove the exact permission call.

Record the unsupported integration as `adapter-required`, not as a hidden assumption.

## Platform boundaries

Platform adapters own registration, events, networking, menus, sign/chest access, claim checks, and loader metadata. They call the shared domain service. Shared code must not import Fabric, Forge, NeoForge, client-only, or claim-mod classes.

Every C2S request must be treated as hostile input. Validate identity, permission, distance, dimension, menu/shop version, quantity, item predicate, cooldown, and rate limit on the server.
