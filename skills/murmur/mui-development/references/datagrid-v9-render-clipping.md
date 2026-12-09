# MUI X DataGrid v9 — multi-line cell clipping & live-data wiring pitfalls

Condensed from the VenaryAdminMUI /users + Dashboard remediation (2026-07-16). These are
the failure modes that produced "names don't show" / "all names blank" / "main route shows
mock data" tickets, and the exact fixes that held.

## 1. Multi-line cell text clipped to BLANK by inherited lineHeight

DataGrid sets each cell's `lineHeight: calc(var(--height) - 1px)` from the grid row height.
When you stack TWO lines (username + secondary display-name) inside a cell with
`flexDirection: column`, the ~71px per-line height pushes both lines out of the
`overflow:hidden` cell box — the text is present in the DOM but rendered out of view, so the
whole column looks empty. This is invisible to `grep`/vision unless you read computed style.

Fix (verified): override the cell content line-height explicitly, do NOT rely on auto height.
```tsx
<Box sx={{ display:'flex', flexDirection:'column', justifyContent:'center',
           gap:0.5, height:'100%', minWidth:0, lineHeight:1.25, py:0.5 }}>
  <Box component="span" sx={{ fontWeight:700, overflow:'hidden', textOverflow:'ellipsis',
                              whiteSpace:'nowrap', lineHeight:1.3 }}>
    {primary}
  </Box>
  {secondary && <Box component="span" sx={{ fontSize:12, color:'text.secondary',
                              overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>
    {secondary}</Box>}
</Box>
```
- `rowHeight={64}` (or higher) on the grid + `gap` between lines. Do NOT set
  `& .MuiDataGrid-row: { height: 'auto !important' }` — it fights the grid and was the
  intermediate broken state.
- Remove any `overflow:hidden` on the inner column `Box`.

## 2. Shared dataGridSx `!important` row min-height beats per-grid rowHeight

If `components/ui.tsx` `useDataGridSx()` has `'& .MuiDataGrid-row': { minHeight: '52px !important' }`,
a per-grid `rowHeight={64}` is OVERRIDDEN and two-line cells still clip. Fix: drop the
`!important` (keep a soft floor `minHeight: '52px'`). One-line fix, fixes EVERY grid.

## 3. `useMock()` evaluated AFTER a conditional hook → whole page renders mock

Symptom: `stats` `useQuery` is created UNCONDITIONALLY at top level, then `if (mock) return ...`
returns mock data below it — so live mode still works, BUT if the early `if (useMock())` return
sits BEFORE the `useQuery` calls, React's rules-of-hooks fire and the component can render in a
mock-only state / throw. Grok's first pass created exactly this.

Correct pattern: call `const mock = useMock();` ONCE, near the top; create all queries
unconditionally; branch only in render: `const s = mock ? MOCK_STATS : stats.data;`. Never put a
`return` for the mock branch above the live `useQuery` calls.

## 4. Hardcoded greeting / owner name is mistaken for "mock data"

The Dashboard greeted `Welcome back, WeedMeister!` as a literal string + a baked `MOCK_STATS`
object. Live users saw a real person's name and thought the page was on fixtures. Real cause:
the page was NEVER wired to the logged-in `me` / `/admin/stats`; it shipped placeholder copy.

Diagnosis checklist when a user says "route shows mock data":
- `grep -c griefer99 dist/assets/index-*.js` — fixture literals present? (0 = not baked; a
  no-flag build may still contain the fixture MODULE as dead code — that's fine, see mui-development §4).
- Fetch the LIVE page, extract `assets/index-*.js`, download it, `grep` for the hardcoded string
  (`WeedMeister`). If it's in the SERVED bundle and the build was no-flag, the bug is a hardcoded
  literal, NOT the mock gate.
- Check the page for `useMock()` placement (pitfall #3) and hardcoded `const MOCK_*`.
Fix: source the greeting from `useAuth().me?.display_name || me?.username || 'Admin'`; map KPI
cards to the real `/admin/stats` response keys; show LoadingState/ErrorState when live, not
`MOCK_STATS`. Keep `MOCK_*` only under the `mock` branch.

## 5. Verify-don't-trust the deployed bundle (cheap, run it)

```bash
cd /var/www/VenaryAdminMUI
export PATH="/root/.nvm/versions/node/v22.22.2/bin:$PATH"
f=$(ls dist/assets | grep -oE 'index-[A-Za-z0-9_-]+\.js' | head -1)
echo "local=$f"
echo "live=$(curl -sk 'https://betaadmin.vonix.network/' | grep -oE 'assets/index-[A-Za-z0-9_-]+\.js' | head -1)"
curl -sk "https://betaadmin.vonix.network/assets/$f" -o /tmp/live.js
echo "fixtures baked? griefer99=$(grep -c griefer99 /tmp/live.js) weedmeister=$(grep -c WeedMeister /tmp/live.js)"  # 0 = live
```
Also confirm no `VITE_USE_MOCK` in shell/env: `echo "${VITE_USE_MOCK:-unset}"`.
