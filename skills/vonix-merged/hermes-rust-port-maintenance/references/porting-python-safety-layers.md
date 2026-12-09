# Porting a Python safety layer to Rust

The deterministic front of a bot — trust gate, scope guard, output scrubber, SSRF
check, table renderer — is the part where "it compiles and the tests are green"
most reliably lies. Read this before writing or reviewing such a port.

## 1. Enumerate the baseline before declaring scope

A "port" that covers the modules you happened to open is a partial port, and the
owner will find out. Measure the baseline first:

```bash
wc -l baseline/nyx/*.py baseline/nyx/guard/*.py baseline/bin/*.py | sort -rn
grep -nE "^(def |class |[A-Z_]+ = )" baseline/nyx/guard/<gate>.py
```

Then hold the two lists side by side: every baseline module maps to a port module,
or it is a stated gap. The module count is not the measure — a 1,400-line gate file
carries dozens of behaviours (`ON_TOPIC_TERMS` membership, per-hook decision tables,
secret redaction, echo detection) that are individually testable and individually
missable.

**Do not advance to the next task while a known gap exists.** Benchmarking,
deploying, or "measuring" a component whose safety layer you know is incomplete
produces numbers about the wrong artifact. Say the gap is open and keep working.

## 2. Regex: the four silent translations

Python `re` and Rust `regex` are close enough to look interchangeable, which is
exactly the problem. Each of these fails *silently* — the pattern compiles and
matches nothing, or matches far too much.

| Python | Rust `regex` | Failure if untranslated |
|---|---|---|
| `(?<=x)` / `(?=x)` / `(?!x)` | **unsupported** | compile error, or a rewrite that drops the assertion |
| `re.findall(r"```")` on one fenced block | same, returns 2 per block | a `>= 2` threshold already fires on ONE block |
| `re.sub` with a backreference to groups | `$1`, not `\1` | literal `$1` in the output |
| `re.escape(term)` then `sub` | `regex::escape(term)` | a config term containing a metacharacter matches far too much |

### Raw strings have no line continuation — the highest-cost trap

Inside `r"..."`, a trailing `\` is a literal backslash and the newline is a literal
newline. A pattern written across lines for readability therefore **requires a
newline in the input** and never matches anything:

```rust
// WRONG: demands "foo\" then a real newline then "bar"
rx(r"(?i)foo\
   |bar")
```

The failure is **asymmetric**, which is what makes it expensive: every test asserting
"this IS blocked" fails loudly, while every test asserting "this is allowed" passes
for entirely the wrong reason. A green-looking suite with a dead safety check.

Fix with one helper that every pattern routes through — no second construction path:

```rust
pub fn rx(pattern: &str) -> Regex {
    let mut folded = String::with_capacity(pattern.len());
    let mut chars = pattern.chars().peekable();
    while let Some(c) = chars.next() {
        if c == '\\' && chars.peek() == Some(&'\n') {
            chars.next();
            while matches!(chars.peek(), Some(' ') | Some('\t') | Some('\r')) { chars.next(); }
            continue;
        }
        folded.push(c);
    }
    Regex::new(&folded).unwrap_or_else(|e| panic!("regex failed: {e}\n{folded}"))
}
```

**Validate the helper on one trivial pattern before writing twenty against it.**
Writing a whole module and *then* discovering the helper was wrong means re-deriving
every pattern's behaviour from its test failures.

### `\"` does not escape inside `r"..."`

A pattern containing a literal double quote (an env-assignment shape, a JSON key)
terminates the raw string at that quote. Everything after it becomes stray tokens and
you get a cascade of forty parse errors pointing at unrelated lines. Use `r#"..."#`
whenever the pattern contains `"`.

### Replacing look-behind

Rust has no look-around, so a boundary assertion becomes a **captured** boundary that
the replacement puts back — otherwise the redaction eats the character before the
match:

```rust
// (?:^|[^A-Za-z0-9._/-]) captures the char BEFORE the path
regex::Regex::new(r"(?:^|[^A-Za-z0-9._/-])((?:/root/|/etc/|/opt/)[A-Za-z0-9._/-]*)")
// replacement: keep group 0 minus group 1, then append the redaction
```

Assert the surrounding text survives. A redaction that deletes the space after the
match produces `[redacted]restart`, which reads to a player as a typo.

## 3. Check ORDER is correctness, not style

A parser with several independent checks is where a port silently inverts a security
decision. Two measured shapes from porting an output scrubber:

- **A convenience heuristic must never run before a security check.** A
  "dotted-quad where every octet ≤ 32 is probably a version string, not an address"
  filter ran first, so `10.0.0.5` — every octet ≤ 32 — was skipped and a **private IP
  address shipped in a public reply**. Order: sensitive-range check first, version
  heuristic second, no exceptions.
- **A fail-closed guard must fire on the dangerous case, not on the common shape.**
  A URL validator returned early when the string contained no `://`, so
  `javascript:`, `data:` and `vbscript:` passed — the exact schemes the guard exists
  to stop. Check an explicit dangerous-scheme list BEFORE any structural test.

Write one test per ordering rule, named for the ordering, and a companion test that
proves the heuristic still works on genuine version strings (`1.21.1`, `3.2.1.0`).
Both directions are required: the heuristic exists because redacting a Minecraft
version destroys a real answer.

Also re-derive compressed forms rather than assuming a pattern generalises. An IPv6
matcher of the shape `(?:[0-9A-Fa-f]{1,4}:){2,7}[0-9A-Fa-f]{1,4}` cannot match
`2a01:4f8::1`, because `::` is two colons with an EMPTY group between them. Require
`{0,4}` groups so the compressed form matches.

## 4. Prove a redaction test is not inert

A redaction test is the easiest test in the suite to write and the easiest to make
vacuous. Two shapes to close:

- **The assertion can be about a value that was never fed in.** Assert on the exact
  string that went into the function, built once and used for both the input and the
  `!contains` check.
- **The function can be a no-op and every test still pass** if the tests only assert
  "output does not contain X" where X was never present. Add a **negative control**:
  stub the function to return its input unchanged, run the suite, and require exactly
  the redaction assertions to go red. A guard never shown to fire is
  indistinguishable from one that cannot fire.

**A redaction layer between you and the file can mislead the repair.** When a read of
source shows `***` or a truncated value where you expected a literal, do not "fix"
it — the file may be correct and the display layer is masking it. Verify by execution
or by raw bytes (`od -c <file> | sed -n '<line>p'`, `sha256sum` of the region) before
editing. Otherwise you rewrite a correct test into a broken one.

Build credential-shaped fixtures from parts so no literal key exists in source:

```rust
let secret = format!("{}{}{}", "sk-", "abcdefghijklmnopqrstuvwxyz", "123456");
```

A committed fake key trains both secret scanners and human reviewers to ignore a real
one, and some output paths will redact it before you can read it back.

## 5. Integration is not presence

A module that exists, compiles, and has green unit tests has proven nothing about the
product. For each ported behaviour, prove it is reachable from the real entry point:

- Drive a **real turn** through the real pipeline against a loopback mock provider and
  a loopback mock backend. Assert on the observed output, not on a struct field.
- Assert the **negative** paths cost nothing: an off-scope request and an injected
  directive must each reach the provider **zero** times. Count calls in the mock.
- Assert the **repair** survives to the output: a mock that returns a provider key, an
  internal path and an admin command in one reply must produce a player-visible reply
  with all three redacted **and** the genuine answer (`1.21.1`) intact.

A catalogue that offers a tool no lane can serve is the same class of defect one level
up: the model insists the capability exists and every call fails. Audit offered-vs-
resolvable at startup and report the unresolved entries rather than letting the model
discover them.

## 6. Report the remaining gap as a number

Readiness output should carry the gap, so "done" is checkable rather than asserted:
corpus pages indexed, tools resolvable locally vs via backend, and every blocker at
once rather than one per restart. A partial port that reports `14 of 18 tools need the
backend` is honest and useful; the same port reporting `READY` is a lie that costs a
debugging cycle later.

## 7. Derive helper parity by RUNNING the original, not by reading it

A ported helper that "looks equivalent" is a guess. Regex-shaped parsers are the worst
case: reading `match(/^(\d+)\s*(s|sec|m|min|h|hr|d|day|w|week)?$/)` does not tell you
whether `2hour` is valid, whether a bare number means seconds or milliseconds, or
whether `"0"` parses to `0` or is rejected as falsy. Those are the exact cases real
commands hit.

**Method: probe the original, capture a table, pin it as a test.**

```bash
# 1. run the ORIGINAL implementation over an adversarial input set
cat > /tmp/parity.js <<'EOF'
const f = require('/path/to/original/_lib.js').parseDuration;
for (const c of ["300","30s","2hour","10sec","0","00","1.5h","2h30m","","abc","-5m"])
  console.log(JSON.stringify(c), '->', JSON.stringify(f(c)));
EOF
node /tmp/parity.js

# 2. run the PORT over the same set and diff the two outputs
cargo run -p <crate> --example parity   # prints the same shape
```

Then commit the table as a single named test — `duration_matches_live_js_parser` with
all 22 `(input, expected)` pairs — so the quirks are pinned rather than folklore. Include
the odd ones: a `"0" -> Some(0)` that looks like a bug is a behaviour someone depends on.

**Preserve deliberate quirks and document why.** Three that were real:

- A unit matched by its **first letter** only, so `2hour` and `10sec` are valid and
  `10y` is not. "Tidying" the parser to exact unit names silently starts rejecting
  commands in use.
- A **bare number means seconds**, not milliseconds — `/mute @user 300` is five minutes.
- **Unknown template placeholders render EMPTY, not literal text.** Players have written
  custom commands around `{nope}` vanishing; emitting the literal braces changes output
  they already rely on.

A parity table is cheap to build and it is the only thing that distinguishes a port from
a rewrite. When the original cannot be run (no runtime on the host), say the parity is
unverified rather than implying it was checked.

## 8. Port the safety gates as executable rules, not comments

When the source module carries an invariant in prose (`// never ban the guild owner`),
the port needs it as a check the compiler and a test can see. Model it as a property on
the action rather than an `if` at each call site:

```rust
impl Action {
    /// Owner immunity and hierarchy flags only matter where a Discord-side
    /// effect exists; a warn or a note changes nothing and stays allowed.
    fn needs_hierarchy(self) -> bool {
        matches!(self, Self::Mute | Self::Kick | Self::Ban | Self::Softban)
    }
}
```

Then test the property directly (`owner_immunity_covers_the_dangerous_actions_only`),
so adding a new destructive action without listing it fails a test instead of shipping
a silent gap. Same shape for the API's own `moderatable`/`kickable`/`bannable` flags:
a port that calls the API anyway gets an error the caller reports as success, so check
the flag and return a distinct `blocked_hierarchy` status.

**Write the case row BEFORE the effect.** A moderation action that fails at the API
still needs an auditable record of the attempt; writing the row after means a failed
action leaves no trace. The consequence is that the recorded effect status must be
truthful — `applied` / `skipped_owner` / `blocked_hierarchy` / `failed` — and a
non-applied status belongs in the operator-visible log, because hiding it makes the log
claim an action that never landed.
