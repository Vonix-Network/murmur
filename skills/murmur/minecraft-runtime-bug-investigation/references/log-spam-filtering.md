# Suppressing per-tick log spam (and the filter that silently does nothing)

A mod logging one line per tick is not cosmetic: ~600 lines/minute is ~6 MB of log per hour, plus the
CPU to format each event, and it buries the lines you need during an incident (on a live server it
produced the session's only `Can't keep up!` warning and made a 90% noise log).

## The trap: `LoggerContext.addFilter` reports success and filters nothing

```java
LoggerContext ctx = (LoggerContext) LogManager.getContext(false);
ctx.addFilter(myFilter);   // WRONG for log events
```

This attaches the filter to the **Configuration**, which filters *configuration* events, not `LogEvent`s.
It compiles, installs, logs an "installed" line of your own making, and the spam keeps flowing. A dev
smoke test on an idle server cannot catch it either, because the spammy mod is not there to emit anything.

### Correct install

Log events are filtered by `LoggerConfig` filters and by appender filters:

```java
ctx.getConfiguration().getRootLogger().addFilter(filter);   // root covers loggers with no own config
for (Appender a : ctx.getConfiguration().getAppenders().values()) {
    if (a instanceof Filterable f) { f.addFilter(filter); }  // Appender itself has no addFilter
}
ctx.updateLoggers();
```

`Appender` does not declare `addFilter` — cast to `org.apache.logging.log4j.core.filter.Filterable`
(`AbstractAppender` implements it). Filtering at the appender is what guarantees the line never reaches
console or disk even if a mod adds its own logger config later.

Extend `AbstractFilter` and override `filter(LogEvent)`; return `Result.DENY` on a regex hit, `Result.NEUTRAL`
otherwise, and guard pattern compilation per entry so one bad regex does not disable the whole filter.

## Prove it with a self-test probe, not an install message

At install time, log one line **through a normal logger** whose text matches pattern 1:

```java
LogManager.getLogger("<the spammy logger name>").info("[VLF-SELFTEST] probe (this line matches pattern 1 ...)");
```

Absence of that marker in `latest.log` is the pass condition; presence means the filter failed. This turns
"I logged that I installed a filter" into an effect check, and it is cheap enough to leave on permanently.
Also make the install line state where the filter went — `installed with N pattern(s) on root + M appender(s)` —
because the count is the tell: a line without the appender count is a different (broken) code path.

## Design defaults

- Match **narrowly**: ship the exact spam line, warn in the config that a pattern like `Error` hides real failures.
- Empty default pattern list in a generic mod; put pack-specific patterns in that pack's config file.
- No mixins needed at all — a log4j filter is loader-version independent, so the same jar ports by editing only
  the `mods.toml` loader/Minecraft ranges.
- Server-side only: `displayTest="IGNORE_SERVER_VERSION"` so clients do not need the jar. Third-party log filters
  on Modrinth/CurseForge commonly declare `client_side=required`, which forces a modpack update on every player
  just to silence a log line — check that field before adopting one.
- Removing a spam line by fixing the emitting mod is still better than filtering it; filtering is the option that
  does not require the other author's cooperation.
