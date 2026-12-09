# Forge loader-boundary linking failures (1.20.1)

Symptoms that share one root shape: a mod's code runs on the wrong side of the
Forge module-layer boundary, so classes link against a different definition than
the bootstrap layer uses.

## 1. `EventSubclassTransformer` resolves superclasses via the thread context class loader

`net.minecraftforge.eventbus.EventSubclassTransformer.getClassLoader()` returns
`Thread.currentThread().getContextClassLoader()`, falling back to the game then
plugin loader only when the TCCL is null. Any class load happening on a thread
whose TCCL is the system/AppClassLoader therefore resolves mod superclasses on
the wrong loader.

Log signature (once per boot, harmless-looking, but it means a class was linked
outside the game layer):

```
[EVENTBUS] Could not find parent <mod>/<Parent> for class <mod>/<Child> in classloader jdk.internal.loader.ClassLoaders$AppClassLoader
[EVENTBUS] An error occurred building event handler
java.lang.ClassNotFoundException: <mod>/<Parent>
  at net.minecraftforge.eventbus.EventSubclassTransformer.buildEvents
  at cpw.mods.cl.ModuleClassLoader.readerToClass
```

Typical triggers: `CompletableFuture.supplyAsync/runAsync/thenApplyAsync(...)` and
`CompletableFuture.delayedExecutor(...)` without an explicit executor — all of
these run on `ForkJoinPool.commonPool()`, whose threads carry the system loader.
Shaded third-party libraries that load classes lazily (Javacord, OkHttp, Jackson)
explode the blast radius because whichever thread sends the request decides the
loader.

Fix:

1. Never run library work on the common pool. Use an owned executor.
2. Set the loader explicitly on your pool threads:
   `thread.setContextClassLoader(MyMod.class.getClassLoader());`
3. Pin/restore the TCCL around the library entry point (cheap, covers unknown
   callers): save `getContextClassLoader()`, set the mod loader, call, then restore
   in a `finally`.

## 2. Never subclass log4j-core types from mod code

log4j lives in the `MC-BOOTSTRAP` module layer for Forge 1.20.1. A mod-loader class
that extends log4j-core (`AbstractFilter`, `Appender`, layout/filter plugins) makes
the JVM resolve log4j-core supertypes — `org.apache.logging.log4j.core.Filter`
declares `MessageSupplier`/`Supplier` overloads — outside that layer.

The failure surfaces far away from the mod:

```
java.lang.LinkageError: loader constraint violation: loader 'MC-BOOTSTRAP' wants to load interface org.apache.logging.log4j.util.MessageSupplier
  at net.minecraftforge.eventbus.EventBus.handleException(EventBus.java:323)
```

`EventBus.handleException` logs through `LOGGER.error(MARKER, () -> new EventBusErrorMessage(...))`,
i.e. a `MessageSupplier` lambda. Once that linkage is poisoned, **every** exception
thrown by **any** event listener becomes a `LinkageError` instead of a log line, and
since it is thrown from `post()` the server dies. Read it as an amplifier, never as
the original fault: the first crash report will show a random listener path
(`ForgeHooks.onPlayerAttack`, `onPostServerTick`, …).

Safe alternatives that keep the same effect:

- change levels only: `org.apache.logging.log4j.core.config.Configurator.setLevel(String, Level)`
  (no subclassing, no `LoggerConfig` surgery);
- or fix/suppress at the library level instead of the logging backend.

## 3. Never ship a log4j SPI descriptor in a mod jar

`org.javacord`-style libraries register `META-INF/services/org.apache.logging.log4j.util.PropertySource`.
A Shadow `mergeServiceFiles()` rewrites that into the jar root pointing at the
*relocated* mod class, so log4j's bootstrap `PropertiesUtil` can be handed a mod
class name. Exclude it in every shaded lane:

```groovy
shadowJar {
    exclude 'META-INF/services/org.apache.logging.log4j.*'
    mergeServiceFiles()
}
```

Verify on the built artifact, not in source: `unzip -l jar | grep -c META-INF/services/org.apache.logging.log4j`
must be 0.

## Evidence discipline

- A `LinkageError` in `handleException` is a symptom; the mod(s) named in the
  *first* frames are usually victims. Check the boot log for the preceding
  TCCL/CNFE lines before assigning blame.
- Grep the pack for duplicate log4j classes before theorising:
  `for j in mods/*.jar; do unzip -l "$j" | grep -q 'org/apache/logging/log4j/util/MessageSupplier.class' && echo $j; done`
  (an empty result rules out a shaded duplicate).
- Runtime confirmation needs a server boot with the patched jar; artifact
  inspection alone proves packaging, not behaviour.
