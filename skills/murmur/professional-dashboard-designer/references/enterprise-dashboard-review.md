# Enterprise dashboard review: correctness before aesthetics

Use this reference when reviewing an existing admin/control-plane dashboard that the owner
calls "not enterprise grade". The highest-value findings are usually correctness defects
in the status model and hard-coded copy, not visual polish.

## Review order

1. **Reconcile live vs source.** Hash the served CSS/JS against the repo asset. If they match,
   the repo is authoritative for the deployed dashboard and source line citations are valid.
   A served HTML diff containing only an injected CDN/challenge script is not asset drift.
2. **Probe the status/health endpoint directly.** Compare every field the UI renders against
   the API response before judging any badge.
3. **Drive each primary navigation target in the authenticated state** and assert the pane
   actually became visible (see `raw-cdp-ui-inspection` for the double-listener probe).
4. **Then** measure typography, touch targets, landmarks, ARIA, and overflow.

## Defect classes that recur

- **Hard-coded count vs live count.** A health predicate asserting `len == 222` while the
  catalog holds 221 makes the service permanently "Degraded" and trains operators to ignore
  red. Search the backend for a literal count and the frontend for the same literal in copy,
  headings, filter labels, and JS fallbacks. Report the live truth and the full literal set.
- **Two listeners on one control.** A tab-switch handler plus a navigation handler on the same
  button id produces "click does nothing" with a login detour in the network trace. Confirm by
  searching the element id across every listener registration.
- **Copy derived from a build-time constant.** Counts, category totals, and "N of M" labels
  must come from the API response, not a literal in markup or a module-scope constant.
- **A prototype tab strip carrying production duties.** Four flat tabs mixing bot tokens,
  API keys, safety controls, panels, charts, and audit logs is an information-architecture
  defect, not a styling defect.

## Recommended target IA for a control-plane dashboard

- Grouped sidebar: **Overview** (state → connections → getting-started checklist → endpoint →
  recent activity) · **Connections** (bots, panels) · **Access & Safety** (keys, safety
  controls) · **Developer** (tool catalog, client setup) · **Observability** (analytics, audit log).
- Split credential surfaces: bot tokens and API keys must not share one visual field —
  different blast radius, different rotation path.
- Split analytics from audit log: a queryable event table is a tool, not a chart.
- Collapse long category directories behind a summary card instead of tiling every category.

## Typography and touch floors

- 12px minimum for functional/label text, 14px body; KPI values 28–32px with tabular numerals.
- 44px minimum touch target at mobile width; count and report every sub-44px control rather
  than describing them qualitatively.
- Run the house design gate against the live URL and report the finding count by class
  (undersized text, line length, nested cards) — a raw exit code is not actionable.

## Evidence discipline

- Separate runtime-confirmed, source-confirmed, and unverified claims.
- Redact tenant ids, key material, bot/panel identifiers, and tenant telemetry from retained
  authenticated captures; preserve layout so the screenshot still evidences the finding.
- Report verified-good controls explicitly so remediation does not regress them.
- A review grants no deployment or effect authority; state that plainly.
