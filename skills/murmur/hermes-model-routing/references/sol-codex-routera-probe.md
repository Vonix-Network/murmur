# SOL/Codex via Routera: fixed-marker probe

Use this reference when Hermes needs GPT-5.6 SOL for an independent read-only advisory or verifier review. It records the tested invocation shape, not a permanent provider entitlement.

## Known-good invocation shape

```bash
printf '%s\n' 'Return exactly ROUTE_PROBE_OK and nothing else.' \
  | codex exec \
      -m openai/gpt-5.6-sol \
      -s read-only \
      --skip-git-repo-check \
      --ephemeral \
      -C /trusted/workdir \
      -o /tmp/sol-route/output.txt \
      -
```

The September 3, 2026 proof completed with exit 0 and transcript identity `model: openai/gpt-5.6-sol`, `provider: routera`, `sandbox: read-only`. Keep the flag set unchanged until a probe demonstrates that a particular flag is the problem.

## Probe gates

1. Use a trusted, disposable work directory and a fresh output path.
2. Run the fixed marker first; require exact marker text, exit 0, and model/provider identity.
3. Reuse the same invocation shape for the substantive review. Keep the candidate read-only and pass only sanitized metadata or local candidate paths.
4. A successful marker proves route/transport identity, not model acceptance, quota, or candidate acceptance.
5. If the marker succeeds but a substantive request returns `402`, record account/budget/entitlement failure for that substantive call. Do not infer unsupported flags or silently simplify the invocation without a separate failing probe.
6. After any material candidate change, run a fresh independent review; a prior SOL verdict does not transfer to a successor hash.

## Safety boundary

SOL returns advisory evidence only. It cannot authorize mutation, deployment, publication, messaging, credential changes, billing, destruction, or other owner effects. Record the exact candidate hash, prompt scope, route identity, output path, verdict, and blockers.
