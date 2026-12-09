# Reaching Muse from outside: route comparison

Muse exposes no public API, so every route is a workaround around that fact. Order them by how much of your account and traffic they expose.

| Route | What it actually is | Trust / risk | When it wins |
|---|---|---|---|
| **Native custom connector** (muse.ai → ask in chat to build one) | Muse writes its own MCP client on its VM and calls your HTTPS endpoint | Meta does not review it; runs without the privilege separation built-in connectors get; credentials sit in Muse's Secure Credentials Store | You want your **own** service reachable, and you control the endpoint's auth and scope |
| **Muse Code CLI stdio** | `mcp_servers` entry in `~/.config/muse/settings.json`, `transport: stdio` | Runs locally as an unsandboxed child process; no network exposure at all | You are the one driving, from your own machine |
| **Third-party OpenAI-compatible shims** (community repos that drive a logged-in browser, or a paid reseller API) | Either automation of your own logged-in Chrome session, or someone else's account pool fronting Muse | Browser-driving shims reimplement or puppet a proprietary encrypted transport and can break with any frontend change; resellers take your credentials and quota through their infra | Only when no first-party path exists and a read-only, non-durable convenience is acceptable |

Prefer the first two. Treat any third-party shim as untrusted code: read the driver, check whether it wants session cookies versus an API token, and never hand it a credential you cannot revoke.

## Route selection rule

Ask which Muse the owner means before designing anything:

- *the muse.ai web app / Meta's agent talking to my systems* → custom connector + public HTTPS endpoint (see the parent skill)
- *me using Muse from a terminal* → Muse Code `mcp_servers`, stdio, no exposure

The two answers look similar in a one-line request and lead to completely different work. `Muse Code` is a separate product from the consumer `muse.ai` agent even though both are "Muse", and only Muse Code reads a local settings file.

## Muse-side setup mechanics (custom connector)

1. In a Muse chat, name the service, the MCP URL, the transport (Streamable HTTP), and the auth method.
2. Let Muse ask for the key through its **secure credential prompt**; typing it into the chat leaves it in conversation history.
3. Ask for a test call and for the connector to be saved as a skill, then re-try from a fresh conversation to prove the saved skill works.
4. Set the connector's approval policy in **Settings → Connectors** to *ask every action*, and keep it there while any write tool is enabled.

Muse's agent runs on a cloud VM, so it cannot reach `localhost`, a LAN address, or a hostname resolving to private space — and it refuses such hosts by design. A tunnel that serves an interstitial warning page instead of the MCP endpoint also fails, because the client posts JSON-RPC to a redirect.

## Availability caveat

Consumer Muse has been region-limited and requires a payment card even on a free tier; verify the current terms before promising a route to someone outside a supported region. Availability is a product fact that changes, so check it rather than restating a remembered list.
