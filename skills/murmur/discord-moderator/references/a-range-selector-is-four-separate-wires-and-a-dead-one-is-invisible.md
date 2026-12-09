<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A range selector is four separate wires, and a dead one is invisible

A chart the owner calls "bad" is usually not a data defect — it is the control surface
misrepresenting live data. Four failures, all of which read as "this is fake":

**The range control must refetch the chart, not just the KPIs.** A chart loader called
once at boot paints correctly and then never responds to anything: every range shows the
same series. Prefer one loader per data source, invoked from the range handler. Verify by
clicking each range and asserting the *caption and axis labels change* — not that the
button gained `is-active`.

```js
const d = await res.json();
renderInsights(d);
loadPlayersChart();   // its own endpoint and bucket resolution — must refetch
```

**Label the x-axis from the SPAN, never from the clock.** A 30-day series labelled
`04:00` reads as one day, which is exactly why real data looks invented. Branch on the
span: `HH:MM` under ~1 day, weekday names under ~8 days, `Mon D` beyond that.

**Say what the numbers are.** `"4 servers · 240 min buckets"` tells an operator nothing
about provenance. Report the span, the bucket size, the total sample count, and each
series' peak in the legend — those are the four facts that distinguish measured data from
a mock. `"4 servers · 24h · 30 min buckets · 96 samples"` plus `peak 10` is evidence.

**Fill under each line when series overlap.** Four coincident lines are unreadable;
a faint area path (opacity ~0.07) beneath each makes overlap legible without hiding
the stroke.

**A range longer than the data's retention is not a bug — say so.** A 90-day selector
over a table whose retention began at migration shows 30 days. State the retention
limit in the report so the owner reads it as data age rather than a broken query.
