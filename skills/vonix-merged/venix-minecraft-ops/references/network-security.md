# Network and Security

`applies_to`: Java Edition servers, Pterodactyl-class hosting, and Velocity-style proxies.
`source_fetched_utc`: 2026-08-07T02:33:48Z
`primary_sources`: https://docs.papermc.io/velocity/ ; https://minecraft.wiki/w/Server.properties

## Boundary

Separate DNS, firewall/allocation, proxy forwarding, authentication, RCON, panel API, and game protocol. Pin which component terminates the public connection and which hostname/port is intended.

For Minecraft domain cutovers, validate a DNS-only A/AAAA record and, when using a non-default port or service target, an `_minecraft._tcp` SRV record. DNS/public cutover is owner authority, not acceptance.

## Proxy and auth

Use the current proxy forwarding mode documented by the target proxy and backend. Do not mix forwarding modes or expose backend ports unnecessarily. Keep `online-mode`, secure profile, forwarding secret, RCON password, panel credentials, and signing material metadata-only; never place values in chat, logs, manifests, or shared KB.

## Verification

Read back DNS/port/proxy configuration structurally, then validate the intended client path: status, authentication, join, forwarding identity, and backend readiness. “Port open” or proxy process `running` is not user-path health.

## "Some players see it online, some see it offline" is a source-IP question, not a DNS one

A server that answers external checkers and the public site while the owner's client shows it
offline is almost never a DNS or SRV problem. When the symptom is **intermittent** and the same
person gets different answers on hostname vs direct IP, measure from more than one source
before touching DNS at all.

**Prove the server is stable first, then prove the vantage differs.** Query the same target from
two networks (a workstation and the production host) in the same minute:

| Observation | Meaning |
|---|---|
| DNS identical across 5+ public resolvers, A and `_minecraft._tcp` SRV both correct | propagation is not the cause; stop looking there |
| TCP connect succeeds, then **zero bytes ever come back** | the port accepts the socket and something discards the payload — a filter, not a dead server |
| Workstation replies in ~50 ms, production host silent on every protocol version | per-source-IP block (allowlist / anti-DDoS / upstream firewall) |
| Same reply bytes and one fingerprint from both IP dial and hostname dial | the server does not branch on handshake host; the hostname path is innocent |
| Silent to a valid handshake **and** to garbage **and** to legacy `0xFE01`, still silent after 180 s quiet | not rate limiting — a quiet gap would have cleared a rate limit |

### A black-hole port looks like a dead server, so classify it explicitly

A TCP connect that succeeds followed by permanent silence is the signature of a drop rule. Do
not report it as "the server is down" or "the ping is flaky": the server is up and answering
other sources. Report **which source address is being dropped** and name the owner action
(allowlist the production egress IP at the host or its DDoS filter).

- **Test the handshake hostname as a variable, not an assumption.** Send the same handshake
  with the DNS name, the bare IP, a foreign name, an empty string, and an over-long string. If
  every variant is silent, the server is not selecting on hostname and no SRV or client-config
  change can fix it.
- **Never conclude from a single vantage.** One network's result is a fact about that network.
- **A relay fallback can hide this indefinitely.** If the site reports a server as online while
  a direct probe is silent, check whether the status path falls back to a third-party status
  API; that fallback answers for the server while proving nothing about reachability from your
  own infrastructure.

## Two status paths for one server will disagree

When a public listing and an admin console show different online states for the same server at
the same moment, they are almost certainly not running the same probe. Find both code paths
before theorising about the server: one commonly uses a richer resolver (including a relay
fallback), the other a bare connect-and-handshake.

- **Reconcile the server's own history, not the UI.** A per-sample latency column that is empty
  only for the affected server, while every other server has values, identifies the samples
  that came from the fallback rather than a direct probe. A near-100% empty ratio on one server
  against a few percent on the rest is proof the direct path has never worked for it.
- **Report the disagreement as the defect** when both paths are supposed to describe the same
  server: a status surface that cannot be trusted is worse than one that shows nothing.

## SRV is frequently resolved and then ignored

Verify that an SRV lookup's **port** is actually used. A resolver that constructs
`_minecraft._tcp.<host>`, discards the record, and then connects to the configured port has
never honoured SRV — it appears to work whenever the SRV port equals the configured one, and
silently fails for every server where they differ. Assert the port from the SRV answer reaches
the socket, not merely that the lookup ran.

A handshake protocol-version field does not gate a status reply on most servers; treat a
client's hardcoded legacy protocol number as a compatibility detail, not the cause of silence.

### Do not verify a status path with a hand-rolled copy of it

When confirming that a relay fallback or status fix works, call it the way the deployed code
calls it. A quick local reimplementation is not the code under test, and a small difference in
headers changes the answer — a bare `urlopen`/`requests` GET to a public status API can return
`online: false` while the same URL with the client's `User-Agent` returns `online: true`.

That false negative is expensive: it arrives *after* a successful deploy, so it reads as the
fix having failed and invites a rollback of working code.

- **Verify through the deployed path** — hit the running service's own endpoint and read its
  answer — or replicate it exactly, including every header the real client sets.
- **Check the service's history/sample record** for the discriminating column (a null latency
  on relay-served samples) rather than trusting a fresh synthetic probe.
- **Use `curl` with the real headers** for a one-off probe; its flag set is less likely to
  silently differ from the client than a hand-written HTTP call.
- When a probe contradicts the deployed surface, suspect the probe first. State in the report
  which one you ended up trusting and why.

