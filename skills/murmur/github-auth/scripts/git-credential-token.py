#!/usr/bin/env python3
"""Disabled legacy helper.

Credential extraction from git stores is not permitted in Hermes. Authentication
must be completed by the owner through gh, SSH, or an approved secret-safe
wrapper outside Hermes.
"""

import sys


def main() -> int:
    # Keep failure text secret-free and do not inspect any credential source.
    print("BLOCKED: legacy credential helper disabled; use an owner-approved auth route", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
