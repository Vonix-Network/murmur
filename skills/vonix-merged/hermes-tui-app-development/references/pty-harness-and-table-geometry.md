# PTY capture and table geometry

Depth for the two always-on rules that are easiest to satisfy on paper and
easiest to get wrong in practice: *prove the app runs* and *prove the layout is
correct*.

## Why `script` is the wrong harness

`script -qec "cmd" /dev/null` looks like the obvious choice and is a trap for any
app that uses the alternate screen (Bubble Tea, ratatui, curses). The sequence is:

1. app starts, framework sends `EnterAlternateScreen`
2. app draws, framework sends `LeaveAlternateScreen` on exit **and erases it**
3. `script` closes its record file
4. the captured file contains only the `Script started` / `Script done` banner

An empty capture is indistinguishable from a silent crash, so the next move is
usually to "debug" a healthy app. Worse, the exit status is whatever the last
pipeline stage was, so a `| head` at the end of the command reports success.

A single frame also tells you nothing about interaction: tabs, cursor movement,
and staged edits only appear after keys are sent, which `script` cannot do
reliably (scripted stdin is not consumed by the framework's input reader).

## The live-reader harness

Own a `pty` pair and read while the process is alive. The essential order is:

```python
master, slave = pty.openpty()
# BEFORE spawn: a 0x0 window makes the app render nothing, and some frameworks
# will not recover from an early zero size.
fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, env=env)
os.close(slave)
```

Then `select` with a short timeout and read chunks until quiet. Send keys with
`os.write(master, b"\t")`, drain again, and repeat per screen. `scripts/pty_smoke.py`
implements this with a `PASS/FAIL` checklist so a run is evidence rather than an
impression.

Two details that bite:

- Set the environment the app needs (provider keys, `TERM=xterm-256color`)
  **before** spawn. A partially configured app may render a refusal screen and
  the checklist then fails on content, not on the thing you were testing.
- `os.read` raises `OSError` on a closed pty. Treat it as end-of-stream, not as a
  test failure.

## Reading the screen: a cursor-addressed grid

Do **not** judge layout from a de-ANSI'd stream. Replacing every escape with
`\n` throws away cursor addressing, so:

- a correctly drawn layout reads as scrambled (fields on separate lines, borders
  detached), and
- a genuinely scrambled layout can read as fine.

The only honest read is to interpret the sequences into a grid and print the
final state:

| Sequence | Meaning | Grid effect |
|---|---|---|
| `ESC[r;cH` | cursor position | set `y = r-1`, `x = c-1` |
| `ESC[2J` | erase display | blank every cell |
| `ESC[K` | erase to end of line | blank the current row from `x` |
| `ESC[Nm` | SGR | set the current foreground for subsequent writes |
| `\r` | carriage return | `x = 0` |
| `\n` | line feed | `y += 1` |

Writes advance `x`, wrapping to the next row at the width. Print the grid row by
row and you are looking at what the operator sees.

If the same frame also needs to be delivered to a human as an image, rasterise
that grid (fixed-width font, one glyph per cell, colour per cell) rather than
screenshotting a terminal window. The grid is the source of truth; the PNG is a
rendering of it.

## Table geometry: what to assert

Three assertions, in increasing order of what they catch:

1. **Every line fits the requested width.** Catches overflow. Necessary and not
   remotely sufficient — it passes while a cell wraps or clips.
2. **Panel borders align.** Top and bottom edge of each bordered block end at the
   same column, and each starts with the expected corner glyph. Catches displaced
   multiline borders, which per-line length checks cannot see.
3. **Row integrity + value completeness.** N data rows occupy exactly N
   consecutive lines (assert the line distance between the first and last row
   marker), and every expected value appears in full. This is the assertion that
   catches the two real failures:

     - **wrapping** — a flexible column granted less than its content wraps the
       cell, splitting one row across several lines and pushing all later rows
       down;
     - **clipping** — a column sized "wide enough" renders short because padding
       and the highlight symbol consume width the constraint list does not show.

Run (3) across a width matrix (e.g. 140/120/110/100/90/80/70/55) rather than one
size. The narrow end is where column-collapse logic is exercised; assert the
collapsed set of columns is deliberate (the wide-only column is *gone*, not
clipped) rather than merely fitting.

## Sizing tables so wrapping cannot happen

Give measured content columns a hard lower bound and let exactly one column be
flexible:

```text
idx    Length(4)              # includes the in-cell cursor marker
model  Min(longest model id)  # cannot shrink below its content
mode   Min(longest mode)
url    Min(leftover budget)   # the only real budget
prof   Min(longest profile)
```

Then truncate every cell to that same budget with a rune-aware shorten helper. A
column that is `Min(content)` and a cell that is pre-truncated to `content`
cannot wrap, so row integrity holds by construction instead of by arithmetic.

Do not hand-compute per-column padding: it was wrong twice in one sitting. If it
seems necessary, verify at two widths immediately.

## Making the guard tests real

For each new geometry or behaviour rule:

1. Write the assertion.
2. **Revert the fix.**
3. Confirm the assertion FAILS.
4. Restore and confirm it passes.

A test that was never seen red is a test whose ability to catch the bug is
unverified — and a *partial* revert can leave it green, which is a signal your
assertion is not pinned to the behaviour you think. When a partial revert does
not turn it red, strengthen the assertion until it does.
