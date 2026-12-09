<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A dashboard that never boots shows the loading placeholder forever

A single-page console with a module-scope `boot()` call is fragile in a way that
looks like a backend outage: the template renders its `Loading…` / `Checking
services…` placeholder, boot throws, nothing replaces it, and there is no visible
error. The API can be perfectly healthy the whole time.

- **Call `boot()` as the LAST statement in the file.** Function declarations hoist;
  module-scope `const`/`let` do not. Every module appended *below* the boot call is
  still in the temporal dead zone when it runs — so appending a feature section
  under an existing `boot()` silently disables the entire page.
- **A test of the pieces is not a test of the page.** Calling each loader by hand in
  the console (`await loadStats()` → ok, `await loadServers()` → ok) proves nothing
  about boot order. Verify the rendered page: the hero text changed away from the
  placeholder, the KPI values are numbers, and a chart/series element exists.
- Prefer an explicit readiness signal over trusting the absence of console errors —
  `window.dispatchEvent(new CustomEvent('app:booted'))` plus a check for it catches
  a boot that died silently.
