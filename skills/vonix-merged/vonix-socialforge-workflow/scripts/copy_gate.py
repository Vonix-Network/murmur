#!/usr/bin/env python3
"""Deterministic curation gate for audience/platform-targeted copy variants.

Usage:
    python copy_gate.py plan.json [--allow-unverified]

Reads a curation plan (shape documented in
references/audience-platform-curation.md), and exits 0 only when every
variant passes. Stdlib only; no network, no writes, no publishing.

Exit codes: 0 = PASS, 1 = FAIL, 2 = plan unreadable.
"""

import json
import re
import sys
import unicodedata

# Limits read VERBATIM from live official docs at authoring time. Anything not
# listed here is UNVERIFIED and fails closed unless --allow-unverified is given.
VERIFIED_LIMITS = {
    "discord": {
        "body_max": 2000,
        "source": "https://docs.discord.com/developers/resources/message",
    },
    "discord_embed": {
        "total_max": 6000,      # combined title/description/field/footer/author text
        "field_name_max": 256,
        "field_value_max": 1024,
        "source": "https://docs.discord.com/developers/resources/message",
    },
    "youtube_video": {
        "title_max": 100,
        "tag_max": 500,
        "source": "https://developers.google.com/youtube/v3/docs/videos",
    },
}

INVISIBLE = re.compile(
    "[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0020-\U000e007f]"
)
IANA_TZ = re.compile(r"^(?:UTC|[A-Z][A-Za-z]+/[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)?)$")
LOCALE = re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


def norm(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text or "")).strip().lower()


def check_variant(v, plan, allow_unverified):
    errs = []
    vid = v.get("id") or "<no-id>"

    for field in plan.get("required_fields", ["id", "platform", "audience", "locale", "text"]):
        if not str(v.get(field) or "").strip():
            errs.append(("MISSING_FIELD", f"{field} empty"))

    text = v.get("text") or ""
    platform = (v.get("platform") or "").strip()

    if INVISIBLE.search(text):
        errs.append(("HIDDEN_CHARS", "zero-width/bidi/tag characters in text"))

    limits = VERIFIED_LIMITS.get(platform)
    if limits is None:
        if not allow_unverified:
            errs.append(("UNVERIFIED_LIMITS", f"no pinned limit for platform '{platform}'"))
    else:
        cap = limits.get("body_max") or limits.get("total_max")
        if cap and len(text) > cap:
            errs.append(("TOO_LONG", f"{len(text)} > {cap} for {platform}"))
        title = v.get("title") or ""
        if limits.get("title_max") and len(title) > limits["title_max"]:
            errs.append(("TITLE_TOO_LONG", f"{len(title)} > {limits['title_max']}"))
        for tag in v.get("hashtags") or []:
            if limits.get("tag_max") and len(tag) > limits["tag_max"]:
                errs.append(("TAG_TOO_LONG", f"{tag[:24]}... {len(tag)} > {limits['tag_max']}"))

    locale = (v.get("locale") or "").strip()
    if locale and not LOCALE.match(locale):
        errs.append(("BAD_LOCALE", f"'{locale}' is not a BCP-47 style tag"))

    tz = (v.get("timezone") or "").strip()
    if tz and not IANA_TZ.match(tz):
        errs.append(("BAD_TIMEZONE", f"'{tz}' is not an IANA Region/City zone"))

    audience = (v.get("audience") or "").strip()
    allowed = plan.get("audiences")
    if allowed and audience and audience not in allowed:
        errs.append(("UNKNOWN_AUDIENCE", f"'{audience}' not in plan audiences"))

    max_tags = plan.get("max_hashtags")
    if max_tags is not None and len(v.get("hashtags") or []) > max_tags:
        errs.append(("TOO_MANY_HASHTAGS", f"{len(v.get('hashtags') or [])} > {max_tags}"))

    allow_links = plan.get("link_allowlist")
    if allow_links is not None:
        for link in v.get("links") or []:
            if not any(link.startswith(p) for p in allow_links):
                errs.append(("LINK_NOT_ALLOWED", link[:60]))

    if plan.get("require_disclosure") and not str(v.get("disclosure") or "").strip():
        errs.append(("MISSING_DISCLOSURE", "disclosure empty"))

    for pat in plan.get("forbidden_patterns") or []:
        if re.search(pat, text, re.I):
            errs.append(("FORBIDDEN_CLAIM", pat))

    return vid, errs


def main(argv):
    if len(argv) < 2:
        print("usage: python copy_gate.py plan.json [--allow-unverified]")
        return 2
    allow_unverified = "--allow-unverified" in argv
    path = next(a for a in argv[1:] if not a.startswith("--"))
    try:
        with open(path, "r", encoding="utf-8") as fh:
            plan = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        print(f"RESULT=FAIL reason=PLAN_UNREADABLE {exc}")
        return 2

    variants = plan.get("variants") or []
    if not variants:
        print("RESULT=FAIL reason=NO_VARIANTS")
        return 1

    failed = 0
    seen = {}
    ids = set()
    for v in variants:
        vid, errs = check_variant(v, plan, allow_unverified)
        if vid in ids:
            errs.append(("DUPLICATE_ID", "id already used by another variant"))
        ids.add(vid)
        key = norm(v.get("text"))
        if key and key in seen:
            errs.append(("DUPLICATE_COPY", f"same text as {seen[key]}"))
        elif key:
            seen[key] = vid
        if errs:
            failed += 1
            for code, detail in errs:
                print(f"FAIL {vid}: {code} {detail}")
        else:
            print(f"PASS {vid}")

    print(
        f"RESULT={'PASS' if failed == 0 else 'FAIL'} total={len(variants)} "
        f"passed={len(variants) - failed} failed={failed}"
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
