---
name: sidecar-orchestration
description: Use when adding, invoking, or isolating Hermes sidecar agents. Hermes stays the only privileged operator; sidecars return candidates only.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/sidecar-orchestration sha256:9a2fdee4c67d3163; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Sidecar orchestration (System Hermes Admin)

## Use this skill when

- installing, planning, or invoking a sidecar (Honcho, Letta, Crawl4AI, Agent Zero, OpenHands, Daytona/E2B);
- deciding whether a request needs a sidecar versus native Hermes tools;
- writing an invocation contract or isolation layout under `/opt/sidecars/<name>/`.

## Do not use it when

- the work is ordinary Hermes search/extract, file edit, or host admin (use native tools);
- the request is to add CrewAI or LangGraph as a second orchestrator (**MUST NOT**);
- disk free is below 8 GiB and the work needs an image or large venv (**STOP**).

## Authority and safety

- Hermes is the **only** privileged operator on this host.
- Sidecars return **candidates only**. Hermes validates evidence before any host effect.
- Sidecars **MUST NOT** receive: `/root` bind-mounts, Hermes home secrets, panel-mcp, KEK, Stripe, Docker socket, host network, privileged mode, host PID/IPC, or device mounts.
- Sidecars **MUST NOT** restart the gateway, mutate `/root/.hermes/config.yaml`, publish, or authorize production effects.
- Isolated root is `/opt/sidecars/<name>/{app,venv,data}` with root-controlled permissions and no shared secret directory.
- Invocation is explicit (Hermes `terminal` / one-shot / documented CLI). No second Discord gateway.

## Inputs and preconditions

1. A named sidecar and a pinned job (goal, allow-paths, forbidden effects).
2. `df -BG /` shows at least **9 GiB free** before any image pull or large pip install (1 GiB margin over the 8 GiB stop floor).
3. Exact upstream identity, version/digest, peak disk estimate, ports, privileges, data paths, and rollback exist in a successor pin. **IF** any of those are missing, **THEN STOP** and do not install.

Phase C packages (Honcho, Letta, Crawl4AI, Agent Zero, OpenHands) are **deferred** until that pin exists. Current ticket `ADMIN-SIDECAR-20260818-P2` installs none of them.

## Workflow

1. Classify the request. **Done when** it is `native-hermes` or `sidecar-candidate`.
2. IF `native-hermes`, THEN use `web_extract` / `jina_extract` / terminal. **Done when** no sidecar is started.
3. IF `sidecar-candidate`, THEN load `references/invocation-contract.md`. **Done when** the request matches the structured candidate schema.
4. Check disk and pin identity. **Done when** free ≥ 9 GiB and the package pin exists, or the job is reported `blocked`.
5. Invoke only the named binary under `/opt/sidecars/<name>/` with no extra mounts. **Done when** a durable candidate artifact exists.
6. Hermes re-reads the artifact and runs fresh gates. **Done when** PASS/FAIL is recorded by Hermes, not the sidecar.

## Stop conditions and pitfalls

- **STOP** if the sidecar asks for host shell, secrets, or Docker socket.
- **STOP** if someone proposes CrewAI/LangGraph as the orchestrator.
- **STOP** if install peak would leave < 8 GiB free.
- A sidecar exit 0 is not acceptance.
- Discord `web_extract` staying on Firecrawl after a plugin add means the **gateway process is stale**, not that extract is uninstalled. Gateway restart is a separate owner effect.

## Verification checklist

- [ ] no Phase C package installed unless a successor pin names it;
- [ ] `/opt/sidecars/<name>` has separate `app`, `venv`, `data`;
- [ ] no bind mount outside the approved tree;
- [ ] candidate artifact exists and Hermes re-read it;
- [ ] `df -BG /` recorded before and after any install.

## Report format

```text
Status: PASS | BLOCKED | DEFERRED
Sidecar: <name or none>
Evidence: <paths, hashes, df, probes>
Forbidden-effects-held: yes/no
Owner action: <only if required>
```

## On-demand references

| Need | Load |
|---|---|
| invocation JSON + deny list | `skill_view(name='sidecar-orchestration', file_path='references/invocation-contract.md')` |
| extract path (http vs Jina) | `skill_view(name='sidecar-orchestration', file_path='references/extract-paths.md')` |
| Luna vs Grok face routes | `skill_view(name='orchestrator-route-packs')` |
