# Mixin 0.8.5 array redirects and successor JARs

Use with Forge 1.18.x Mixin 0.8.5 candidates that wrap primitive arrays (`boolean[]`, etc.) in atomics. Isolated packaged boot of the **exact** JAR is a separate gate from independent review of an earlier pin.

## AASTORE in mixin field initializers

Mixin 0.8.5 `getInitialiser` copies mixin field initializers into the target and **blacklists `AASTORE` (opcode 83)**. This crashes at apply:

```text
InvalidMixinException: Cannot handle AASTORE opcode (0x53) in class initialiser
new AtomicReferenceArray<>(new Boolean[]{false, false, false, false})
```

Safe shape: `new AtomicReferenceArray<>(4)` (`<init>(I)V`, `iconst_4`). No array literal. No `<clinit>`. Fill slots in `@Inject … <init> RETURN` with `compareAndSet(i, null, false)` only — never get-then-set(`false`), which can clobber a concurrent `true`. Writes: `CAS(false, value)` then `CAS(null, value)`. Never overwrite `true` with `false`.

## `array=set` does not see a delayed BASTORE

A `@Redirect` `FIELD` + `array=set` matches **adjacent** `GETFIELD` + `BASTORE` (constructor NBT loads). It does **not** match `GETFIELD` then ~30 insns then `BASTORE` across an invoke (Isle of Berk: `DesertPyramidPiece.postProcess` / `createChest` / SRG `m_5606_`).

Observed: Mixin 0.8.5 `InjectionError` `0/1` on `redirectPostProcessSetHasPlacedChest`, no `Done (`, AASTORE already gone. Constructor `array=set` and `postProcess` `array=get` still matched.

Do **not**: keep `defaultRequire: 1` / `require=1` on that injector; set `require=0`; use `method="*"` to hide the miss.

Capture the delayed vanilla store with `@Inject(method = "postProcess", at = @At("RETURN"))` plus `@Shadow` of the original array. Mixin-handler `@Shadow` reads do not hit the target-class `array=get` redirect. Copy **only** `true` into the atomic so placement stays monotonic.

## Acceptance vs the JAR the owner tests

Independent verification of pin A does **not** cover pin B. Isolated boot of pin A does **not** cover pin B.

If pin A was accepted and then **failed isolated Forge boot**, and a successor exists that removes that injector / otherwise addresses that exact failure:

- that successor is the JAR to send when the owner asks for “the jar with the updates”;
- do **not** keep recommending pin A because it still has the old verifier signatures;
- freeze the successor, rerun parent gates, and run one required independent exact-artifact verifier; use an additional reviewer only when the owner or named lane contract explicitly requires it;
- a Sol ACCEPT of pin A never transfers.

When the owner will install the JAR themselves, attach the exact successor artifact and stop Hermes upload/restart. If it dies, remove **only** that mod; leave unrelated performance/deadlock companions.

Isolated boot of the successor remains residual until actually run. A verifier APPROVE without that boot is code acceptance, not packaged-runtime proof.
