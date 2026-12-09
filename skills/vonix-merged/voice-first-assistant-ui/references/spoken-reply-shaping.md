# Shaping an agent's reply for speech instead of for a screen

## The defect this prevents

A text agent's persona optimises for a reader: concise, evidence-first, "prefer a
list of facts over a paragraph". Read that aloud and it becomes symbol soup —
file paths spelled character by character, hashes, `--flags`, backticks and
asterisks announced as punctuation, a five-item list droned as one clause.

This is not a rendering bug. The shape is decided when the tokens are generated,
so no client-side stripping, regex or markdown filter recovers a sentence that
was written to be scanned. The prompt has to change.

## Make the mode a request field, not a client hint

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ReplyMode {
    #[default]
    Text,
    Voice,
}
```

- A closed enum, not a `String`: an unknown value must not silently become a mode
the caller did not ask for.
- `#[serde(default)]` so absence means `Text` and every existing client is
unaffected.
- Carry it down the whole turn path — HTTP handler, SSE/spawned task, runner
construction. A task that captures the message but not the mode answers a spoken
conversation in screen prose. Move them together: `let (message, mode)` at the same
point.

## Append, never replace

```rust
fn system_prompt_for(mode: ReplyMode) -> String {
    match mode {
        ReplyMode::Text  => BASE.to_string(),
        ReplyMode::Voice => format!("{BASE}\n\n---\n\n{VOICE_ADDENDUM}"),
    }
}
```

The voice document changes **how the reply is shaped**, never the agent's rules.
Replacing the prompt would turn voice into a privilege-escalation channel: an
operator could get an answer by speaking that the text surface refuses, and the
honesty/scope/secrecy rules would evaporate the moment someone used a microphone.

State that reason in a comment next to the composition, because "append instead of
replace" looks like a style choice until someone knows what it is defending.

## What the voice addendum must say

Write for the ear, and be specific — a vague "be conversational" changes nothing:

- No markdown. No headings, bullets, tables, bold, italics. A star or backtick is
  read aloud.
- Never read code or symbols aloud. No paths character by character, no JSON, no
  flags, no hashes, no regex, no shell commands. If a command matters, say what it
  *does* — "I checked the workspace directory" — and leave the literal in the
  transcript.
- Never spell out an identifier: hash, PID, token, version-with-dots.
- One to three sentences. Never more than four.
- No lists. Convert to the one fact that matters plus one qualifier.
- Durations and quantities as words ("about four minutes"), currency and counts can
  stay numeric.
- Ask at most one question and make it answerable in a word.
- Offer two real options as a sentence; never ask the operator to pick from a
  numbered list.

## The screen keeps what the ear refuses

Paths, code blocks, tables, diffs and result lists belong on the visual surface.
The spoken reply says one sentence naming it — "I put the failing tests on screen"
— and the detail goes out through a panel/render call or stays in the transcript.
Never read out what has already been drawn.

This is what makes a two-mode UI coherent: the toggle changes the *channel*, and
voice mode routes structured output to the visual surface instead of suppressing it.

## Silence is a valid answer

A voice assistant that replies to background speech is worse than one that misses
a word. Give the model a marker for "no answer is right" and honour it:

```rust
const SILENT_MARKER: &str = "[silent]";

fn shape_reply(raw: String, mode: ReplyMode) -> (String, bool) {
    if mode != ReplyMode::Voice { return (raw, false); }
    let t = raw.trim();
    if t.eq_ignore_ascii_case(SILENT_MARKER) || t.is_empty() {
        return (String::new(), true);
    }
    (raw, false)
}
```

- Strip the marker so it never reaches a speaker as the word "silent".
- Report it as its own stop reason (`"silent"`), not `completed` with an empty
  body — an empty completed turn is indistinguishable from a truncation bug.
- Keep the token counts. The model did run; reporting zero tokens makes the spend
  ledger disagree with the bill.
- In **text** mode do not strip the marker: if an operator types that literal, a
  text turn may echo it. Stripping it there is the runtime editing a reply.
- Recognise it case-insensitively and with surrounding whitespace, since a model
  will not reproduce exact padding.

## Prove the prompt composition, not the model output

Assert on the assembled prompt. Asserting on a rendered reply tests the model and
is unfalsifiable inside a test suite; asserting on the prompt string tests the
wiring, which is the thing that can be wrong.

```rust
#[test]
fn voice_mode_appends_the_addendum_rather_than_replacing_the_rules() {
    let (text, voice) = (prompt_for(Mode::Text), prompt_for(Mode::Voice));
    for rule in ["You do not invent.", "Secrets stay secret.", "You respect scope."] {
        assert!(voice.contains(rule), "voice mode dropped an operating rule: {rule}");
    }
    assert!(voice.starts_with(&text), "voice must be the operating prompt plus an addendum");
    assert!(voice.len() > text.len());
}

#[test]
fn text_mode_uses_the_operating_prompt_alone() {
    assert!(!prompt_for(Mode::Text).contains("This conversation is **spoken**"));
}
```

### The test that passes when the code is broken

A first version of these tests **passed a mutation**: replacing the append with a
swap (`Voice => VOICE_ADDENDUM`) left all nine tests green. The cause was that the
test-facing probe had *copied* the composition instead of calling it, so the
mutation never reached the code under test.

- Make any test-facing projection **delegate** to the shipped function. A copy lets
  both drift together and certifies behaviour it never ran.
- Then run the mutation and require a **named failing assertion**:

```
MUTATED: voice replaces rules
voice mode dropped an operating rule: You do not invent.
test result: FAILED. 8 passed; 1 failed
```

- Restore and re-verify green before citing the evidence.

## Exposing the rules to tests without opening the module

When the prompt assets live in a private module, add a narrow public probe beside
them rather than making the asset module public:

```rust
pub mod reply_mode_probe {
    pub enum Mode { Text, Voice }
    pub fn prompt_for(mode: Mode) -> String { super::system_prompt_for(mode.into()) }
    pub fn shape(raw: &str, mode: Mode) -> (String, bool) { super::shape_reply(raw.into(), mode.into()) }
}
// and in lib.rs so an integration test can reach it:
pub use service::reply_mode_probe;
```

A test needs the two strings and the silence rule, not the server. Prefer the narrow
probe over widening the module's visibility.

## Pitfalls

- **Anchoring a `replace` on a struct body silently swallows the line above it.**
  Replacing `struct Foo {\n    a: String,` re-emits the struct without the
  `#[derive(Deserialize)]` that sat on the preceding line, and the error surfaces as
  `cannot find attribute 'serde' in this scope` — pointing at the attributes, not the
  missing derive. Read the three lines above any struct before replacing its body.
- **Two config sources for one value will disagree.** A status route reading the
  environment plus a settings store defaulting elsewhere gives the operator one
  answer and the request path another. Pick the authoritative source and make the
  other read it.
- **Changing a struct field count breaks every hand-built literal.** Grep all
  construction sites for the type before adding a field; the compiler reports one
  missing field per build, so fixing only what it names costs a build cycle per site.
