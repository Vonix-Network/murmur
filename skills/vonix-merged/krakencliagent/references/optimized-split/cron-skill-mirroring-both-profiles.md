# Cron skill mirroring (BOTH profiles)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

Cron runs in `default` profile but the skill body lives in `trader`. After ANY edit to either copy:

```bash
cp /root/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py \
   /root/.hermes/skills/kraken-trader-tick/scripts/handle_tick.py
diff -q /root/.hermes/profiles/trader/skills/kraken-trader-tick/SKILL.md \
        /root/.hermes/skills/kraken-trader-tick/SKILL.md
```

`patch`/`write_file` from a default-profile session into `~/.hermes/profiles/trader/...` requires `cross_profile=True`.
