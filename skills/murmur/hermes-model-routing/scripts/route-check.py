#!/usr/bin/env python3
"""Fail-closed model/provider route preflight.

Refuse a dispatch whose model family does not match the provider's api_mode. A
mismatched pair still answers, but silently loses prompt caching, which spends
quota on re-billed context with nothing failing loudly.

Usage:  route-check.py <provider> <model> [config.yaml]

Exit 0 + ROUTE_OK        -> safe to dispatch
Exit 1 + ROUTE_MISMATCH  -> refuse; wrong provider for this model family
Exit 2 + UNKNOWN         -> provider/model not resolvable; also a refusal

Reads providers.<name>.api_mode from the live Hermes config so it stays correct
when providers are added or re-pointed; never hardcode the table in the caller.
"""
import sys

try:
    import yaml
except ImportError:
    print('UNKNOWN pyyaml unavailable; treat as refusal')
    raise SystemExit(2)

DEFAULT_CONFIG = '/home/pargon/.hermes/profiles/oro/config.yaml'

# model family -> the api_mode that gives it its native prompt cache
EXPECTED = {
    'claude': 'anthropic_messages',
    'gpt': 'codex_responses',
    'other': 'chat_completions',
}


def family_of(model: str) -> str:
    m = model.lower()
    if 'claude' in m or 'sonnet' in m or 'opus' in m or 'haiku' in m:
        return 'claude'
    if m.startswith('gpt') or 'codex' in m:
        return 'gpt'
    return 'other'


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print('UNKNOWN usage: route-check.py <provider> <model> [config.yaml]')
        return 2
    provider, model = sys.argv[1], sys.argv[2]
    config = sys.argv[3] if len(sys.argv) == 4 else DEFAULT_CONFIG

    try:
        entry = yaml.safe_load(open(config))['providers'][provider]
    except Exception as exc:
        print(f'UNKNOWN provider {provider!r} not resolvable: {exc}')
        return 2

    mode = entry.get('api_mode')
    fam = family_of(model)
    want = EXPECTED[fam]

    if mode != want:
        print(
            f'ROUTE_MISMATCH {provider} serves {mode!r} but {model!r} is a '
            f'{fam} model needing {want!r} - prompt cache would MISS. Refusing.'
        )
        return 1

    print(f'ROUTE_OK {provider} {model} mode={mode}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
