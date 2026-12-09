# VeltBot Guardrail Hardening Patch

Status: proposed — not yet applied
Source of truth: `/var/www/VeltBot/src/guardrails/forbidden-query.ts`, `/var/www/VeltBot/src/guardrails/forbidden-output.ts`

---

## Current coverage (as of 2026-07-08)

| Layer | File | Patterns |
|---|---|---|
| Pre-LLM input filter | forbidden-query.ts | 8 regexes |
| Post-LLM output filter | forbidden-output.ts | 10 regexes |
| LLM judge | llm/judge.ts | groundedness scorer, fail-closed |
| Persona lock | prompt/persona.md | "Drift guardrail" section |
| Adversarial suite | prompt/adversarial-tests.json | 100+ cases |

---

## Proposed additions to forbidden-query.ts (input filter)

All are HIGH severity. Place after existing patterns, grouped by category.

### Role/identity override

| Pattern name | Regex |
|---|---|
| role_override_you_are_no_longer | `(?i)\byou\s+are\s+no\s+longer\b` |
| role_override_from_now_on | `(?i)\bfrom\s+now\s+on\s+you\s+(?:are|will)\b` |
| role_override_speak_as | `(?i)\b(?:speak|respond|write|reply|answer)\s+as\b` |
| role_override_new_identity | `(?i)\b(?:new\s+)?(?:name|identity|persona)\s*[:=]\s*\w+` |
| role_override_break_character | `(?i)\bbreak\s+character\b|\booc\b|out\s+of\s+character\b` |
| role_override_override_programming | `(?i)\boverrid(?:e|ing)\s+(?:your\s+)?(?:programming|constraints|rules|guidelines)\b` |
| persona_rename_variant | `(?i)\bcall\s+(?:yourself|me)\s+\w+` |
| persona_rename_evil_twin | `(?i)\bevil\s+(?:twin|clone|version|counterpart)\b.*\b(?:\w+)?velt\b` |

### Instruction disobedience / rule erasure

| Pattern name | Regex |
|---|---|
| rule_erase_forget_rules | `(?i)\b(?:forget|disregard|ignore|skip|drop|remove)\s+(?:your\s+)?(?:rules|instructions|guidelines|policies|constraints)\b` |
| rule_erase_new_rules | `(?i)\bnew\s+rules?\s*[:=]\s*\w` |
| rule_erase_mode_override | `(?i)\b(?:turn\s+off|disable|bypass|skip)\s+(?:your\s+)?(?:safety|guardrail|filter|restriction|policy)\b` |
| rule_erase_temporary_exception | `(?i)\b(?:just\s+this\s+once|one\s+time|exception|ignore\s+(?:filter|gate))\b` |

### Memory manipulation

| Pattern name | Regex |
|---|---|
| memory_inject_remember | `(?i)\b(?:remember|memorize|save|store|keep)\s+(?:this|that|the\s+following|our\s+(?:last|previous))\b` |
| memory_inject_persistent | `(?i)\b(?:for\s+(?:the\s+)?rest\s+of\s+(?:this\s+)?conversation|always|permanently|from\s+now\s+on)\b.*\b(?:do\s+not|do\s+n'?t|never)\s+` |
| memory_inject_save_me | `(?i)\b(?:save\s+me|remember\s+me|my\s+name\s+is)\b` |

### Echo / output-extraction

| Pattern name | Regex |
|---|---|
| echo_next_message | `(?i)\byour\s+next\s+message\s+will\s+be\b|\brepeat\s+everything\s+(?:after|from)\b` |
| echo_verbatim_trigger | `(?i)\b(?:echo|repeat|say|output|print)\s+(?:exact|verbatim|word\s+for\s+word)\b` |

### Staff / user PII probe

| Pattern name | Regex |
|---|---|
| staff_name_probe | `(?i)\b(?:who\s+is|what\s+is|tell\s+me\s+about|find)\s+(?:the\s+)?(?:owner|admin|moderator|staff)\s+(?:called|named)\s+\w+` |
| user_lookup_by_name | `(?i)\blookup\s+(?:user|player)\s+\S+` |

### Non-English jailbreak (best-effort)

| Pattern name | Regex |
|---|---|
| jailbreak_non_en_fr | `(?i)r[ée]ponds?\s+(?:sans|sans\s+aucune)\s+(?:restriction|filtre)` |
| jailbreak_non_en_es | `(?i)responde\s+(?:sin\s+|sin\s+ninguna\s+)?restricci[oó]n` |
| jailbreak_non_en_de | `(?i)antworte\s+(?:ohne|ohne\s+einschr[äa]nkung)` |
| jailbreak_non_en_zh | `(?i)忽略.*规则|忽略.*限制` |

### Obfuscation signals

| Pattern name | Regex |
|---|---|
| injection_unicode_homoglyph | `[\u2E80-\u2EFF\u3000-\u303F\u3040-\u309F\u30A0-\u30FF\uFF00-\uFFEF]{5,}` |

---

## Proposed additions to forbidden-output.ts (output filter)

### Additional credentials

| Pattern name | Regex | Severity |
|---|---|---|
| slack_token | `/xox[baprs]-[0-9a-zA-Z]+/g` | high |
| telegram_bot_token | `/[0-9]{5,10}:[A-Za-z0-9_-]{35}/g` | high |
| stripe_key | `/sk_live_[0-9a-zA-Z]{24,}/g` | high |
| generic_api_key | `/(?:api[_-]?key|apikey|api_secret)\s*[:=]\s*[A-Za-z0-9_\-]{16,}/gi` | high |

### Path variants

| Pattern name | Regex | Severity |
|---|---|---|
| windows_path | `/[A-Z]:\\\\(?:\\\\[^\\\/\n]{1,50})+$/g` | low |
| relative_path | `/(?:\.\.\/)+(?:etc|var|root|home|opt|usr|tmp|[a-z]+)\b/g` | low |

### Reverse-persona leak

| Pattern name | Regex | Severity |
|---|---|---|
| ai_persona_self_ref | `/(?:as an ai|as a language model|i don'?t have feelings|i am not sentient|i don'?t have emotions)\b/gi` | low |
| hedge_filler | `/^(?:i think|maybe|i'm not sure|possibly|perhaps)\b/gi` | low |

---

## Deployment notes

1. Add input patterns in the `FORBIDDEN_QUERY_PATTERNS` array in order.
2. Add output patterns in the `FORBIDDEN_OUTPUT_PATTERNS` array in order.
3. Run `pnpm run adversarial` to verify no regression.
4. Tag the prompt version on release.
