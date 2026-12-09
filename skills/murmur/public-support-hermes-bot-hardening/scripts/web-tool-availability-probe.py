#!/usr/bin/env python3
"""Prove whether the firecrawl-via-Nous-gateway web backend is available.

CRITICAL: run with the Hermes VENV python, sourcing the service .env, as the
service user. System python (missing httpx) or bare env-var checks will lie
and report the backend dead when it is actually available off the Nous OAuth
token (resolved from auth.json, NOT from a NOUS_API_KEY env var).

Usage:
  sudo -u <svcuser> bash -c '
    set -a; source /opt/<svc>/hermes_home/.env 2>/dev/null; set +a
    export HERMES_HOME=/opt/<svc>/hermes_home
    /usr/local/lib/hermes-agent/venv/bin/python web-tool-availability-probe.py
  '
"""
import os
import sys

sys.path.insert(0, "/usr/local/lib/hermes-agent")

try:
    import tools.web_tools as wt
    print("configured backend:", wt._get_backend())
except Exception as e:  # noqa: BLE001
    print("backend resolve err:", repr(e))

try:
    from plugins.web.firecrawl.provider import (
        check_firecrawl_api_key,
        _has_direct_firecrawl_config,
        _is_tool_gateway_ready,
    )
    print("has_direct_firecrawl_config:", _has_direct_firecrawl_config())
    print("is_tool_gateway_ready:", _is_tool_gateway_ready())
    print("check_firecrawl_api_key (is_available):", check_firecrawl_api_key())
except Exception as e:  # noqa: BLE001
    print("firecrawl probe err:", repr(e))

# Boolean-only env presence (NEVER print secret values)
for var in ("NOUS_API_KEY", "FIRECRAWL_API_KEY", "FIRECRAWL_API_URL",
            "FIRECRAWL_GATEWAY_URL", "TOOL_GATEWAY_DOMAIN",
            "TOOL_GATEWAY_USER_TOKEN"):
    print(f"env {var} set:", bool(os.getenv(var)))

try:
    import tools.web_tools as wt
    print("nous access token resolves:", bool(wt._peek_nous_access_token()))
    mg = wt.resolve_managed_tool_gateway(
        "firecrawl", token_reader=wt._peek_nous_access_token
    )
    print("managed gateway resolves:", mg is not None)
    print("managed_nous_tools_enabled:", wt.managed_nous_tools_enabled())
except Exception as e:  # noqa: BLE001
    print("gateway resolve err:", repr(e))

# Interpretation:
#   is_available True  -> backend fine; if bot still says "no web tool",
#                         it's the model (see SKILL.md "it's the MODEL").
#   is_available False AND nous token resolves False -> genuinely no web
#                         backend: add FIRECRAWL_API_KEY or re-auth `hermes auth`.
