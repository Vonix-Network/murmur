# Static guest-only auth route guard reference

Use this reference when a static Astro/SSR page renders login or registration markup but the browser must divert already-authenticated users away from the route.

## Contract

- Signed-out visitors must still receive the server-rendered form immediately.
- A confirmed authenticated user must be redirected away from `/login` and `/register`.
- Existing auth API calls, cookie/session handling, validation, 2FA handoff, and successful-login `next` behavior remain unchanged.
- The guard is client-side because the static server cannot inspect an HttpOnly session cookie during page generation.
- Do not claim an authenticated browser redirect was exercised unless a real authorized browser session was actually used.

## Implementation pattern

1. Reuse the existing session bootstrap/probe (`ensureBoot()`, `me()`, or the equivalent already used by the site header). Do not introduce a second auth endpoint or alter the auth client merely to add the route guard.
2. Add an explicit `guestOnly`/equivalent prop to the shared auth shell. Pass it only from the login and registration forms.
3. In the shell's mount hook:
   - return immediately when the opt-in flag is false;
   - await the existing probe;
   - return for `null`, errors already normalized by the existing probe, or component teardown;
   - only a truthy confirmed user may redirect.
4. Resolve the existing safe `next` target against the current origin. If it resolves to same-origin `/login`, `/login/`, `/register`, or `/register/`, replace it with `/` to prevent a redirect loop. Use `window.location.replace(target)` rather than a history-adding navigation.
5. Leave the SSR form markup visible. Do not hide the form while the session probe is pending; this preserves guest usability and avoids repeating the prior reveal-state defect.

Illustrative Svelte shape (adapt names to the repository):

```svelte
<script lang="ts">
  import { onMount } from 'svelte';
  import { ensureBoot, nextUrlFromLocation } from '~/lib/auth';

  interface Props { guestOnly?: boolean; /* other shell props */ }
  let { guestOnly = false /* other props */ }: Props = $props();

  onMount(() => {
    if (!guestOnly) return;
    let active = true;
    ensureBoot().then((user) => {
      if (!active || !user) return;
      let target = nextUrlFromLocation();
      try {
        const resolved = new URL(target, window.location.origin);
        const path = resolved.pathname.replace(/\/+$/, '') || '/';
        if (
          resolved.origin === window.location.origin &&
          (path === '/login' || path === '/register')
        ) target = '/';
      } catch {
        target = '/';
      }
      window.location.replace(target);
    });
    return () => { active = false; };
  });
</script>
```

The exact target validation remains owned by the existing `next` helper. The loop check is a narrow defense for the guest-only routes and must not silently replace the repository's cross-origin policy.

## Candidate gates

Run these before any production effect:

- Freeze a candidate/base comparison. Confirm the source delta is limited to the shared shell plus the two guest forms, unless an additional change is explicitly required.
- Verify the auth client and non-guest auth forms are byte-identical when the task does not require auth-client changes.
- Run the real build and typecheck; retain exit codes and logs.
- Inspect generated `/login/` and `/register/` HTML: one form each, expected required fields, no hidden auth-grid/reveal state, and the expected submit controls.
- Inspect the emitted shell bundle for the compiled authenticated-user branch and `location.replace`; verify the route HTML references assets that exist.
- Exercise a local static HTTP server for the two routes when possible. This proves delivery of the generated artifact, not authenticated behavior.
- Pin the candidate with a canonical digest and a complete source/dist manifest. Have an independent verifier recompute the pin and review the exact candidate, not just a worker report.

## Production gates

- Production publication is a separate owner-authorized effect even after candidate acceptance.
- Before exchange, confirm the live tree is unchanged from the deployment preflight and preserve a byte-identical rollback copy.
- Prefer an atomic directory exchange; do not mutate Nginx, the auth API, CORS, DNS, or credentials for this frontend-only change.
- After exchange, verify the active tree against the candidate manifest, origin and public `/login/` and `/register/` responses, the public shell bundle hash, representative public routes, Nginx syntax, and service health.
- Record the rollback path and all effects withheld. Repeat public checks to catch stale service-worker/CDN asset behavior.

## Reporting language

Say “source and compiled-bundle guard verified” when no real authenticated browser session was available. Say “authenticated redirect runtime-verified” only after a real authorized session follows the route and the observed final URL is read back. Never use credentials in a fixture, retain cookies/tokens in evidence, or infer browser behavior from HTTP 200/static markup alone.
