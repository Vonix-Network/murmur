# Rendering model markdown in the transcript

A model answers in markdown. If the renderer only classifies individual lines, the
answer is displayed as its own source: a pipe table becomes one paragraph of pipes,
`**bold**` stays literal, and a fenced block with blank lines is chopped into
paragraphs. Build a **block parser with a cursor**, not a `for` over lines, because
every block except a paragraph consumes a variable number of lines.

## The block loop

At each line, test in this order and let each case consume what it owns:

| block | consumes | rule |
|---|---|---|
| fence ```` ``` ```` / `~~~` | until the closing fence | blank lines inside are code; an **unclosed** fence runs to end of input rather than dumping the remainder as prose |
| table row `|…|` | header + optional separator + body rows | see below |
| `---` / `***` | one line | a rule, before bullet parsing sees it as a list item |
| `#`×1-6 | one line | **cap the depth** (h1 → h4): the transcript already sits inside a page with its own heading structure |
| `>` | a run of quote lines |
| `-`/`*`/`+` | a run of items |
| `1.`/`1)` | a run of items |
| blank | skip |
| anything else | until the next block starter or blank | a paragraph is **one** `<p>`, not one per line |

Order matters: the rule pattern must precede bullets (`- - -` is a rule, not a list
item), and a table row must precede a paragraph or the pipes get swallowed.

## Tables need four things beyond the obvious cell split

1. **Detect the separator row** (`|---|:--:|---|`) and derive per-column alignment from
   the colons. It is optional — a table without one still renders.
2. **Pad short rows to the header width.** A ragged row otherwise collapses the column
   count and shifts every later cell.
3. **Scroll the table, not the transcript.** Wrap it in an `overflow-x: auto` container;
   a wide table must never make the message column scroll sideways.
4. **Drop the last row's bottom border.** It doubles the wrapper's own border and reads
   as two tables stacked.

```js
function cellsOf(row) {
  let t = row.trim();
  if (t[0] === '|') t = t.slice(1);
  if (t[t.length - 1] === '|') t = t.slice(0, -1);
  return t.split('|').map((c) => c.trim());   // splitting on | is enough: no escaping in practice
}
```

## Security: the renderer is the XSS surface

A model's answer is untrusted — it can quote a page, a file, or a user. Two rules, both
worth a test each:

- **No `innerHTML`, ever.** Build nodes and set `textContent`. `<img src=x onerror=…>`
  quoted by the model must render as *visible characters*, and the gate asserts
  `querySelectorAll('img, script').length === 0`.
- **Allowlist link schemes** (`https?:`, `mailto:`, `/`, `#`). A `javascript:` target
  renders as its **text with no anchor** — the label survives, the scheme does not.

Parse inline spans by hand in this order: code, then bold, then italic, then link.
Code first so `**` inside a backtick span stays literal.

## A lazy code-span regex eats spaces

```js
/^`[^`]+`/        // WRONG: greedy-but-lazy, matches across spaces and eats the gap
```

The intent is "short span, no spaces", but `[^`]+` is a negated class, not bounded
length — it happily swallows `code` and the words after it. Bound the span:

```js
/^`[^`\n]+`/.exec(rest)          // one line, no nested fence
```

Test inline rendering on text like ``use `a`, *b* and **c**`` — a span bug shows up as
misplaced text, not as an exception.

## Loading it in a jsdom gate

A UMD file exposes both a page global and a module export. **jsdom without
`runScripts` does not execute `<script>` elements**, and `window.eval(source)` runs the
wrapper with the wrong `this`, so the global never gets set — both fail with
`Cannot read properties of undefined`.

Load it the way the test can see it:

```js
const markdown = require(path.join(__dirname, '..', 'zeon-markdown.js'));
```

and exercise it against a fragment: `markdown.render(host, text, doc)`. Assert on the
resulting nodes (`thead th` texts, `tbody tr` count, `td` alignment), not on an HTML
string — a string comparison reintroduces exactly the markup-parsing you are avoiding.

## Fallback, and what "unknown block" means

- If the renderer fails to load, fall back to the previous line renderer. A missing
  script must degrade to **plain prose**, never to a blank message.
- An unrecognised block renders **verbatim** as text. A table that fails to render must
  look wrong, never look empty — a silently dropped block is the same class of defect as
  a silently swallowed reply.

## Typography notes that survive review

- Monospace for code and inline code, **not** for table bodies: a stock list in mono is
  harder to scan than in the UI face.
- No zebra striping in a dark theme — two tones read as two stacked tables. A hairline
  row rule plus a soft hover does the job.
- A model's link is not a control: underline it, do not style it as a button.
