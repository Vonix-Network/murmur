# Numerical port parity

The recipe for porting a C math/numeric family to Rust when the Rust must be
*provably* identical, not merely plausible. Applies to `libultra/gu`-style
geometry math, fixed-point conversion, table-driven transcendental functions, and
any family where a rounding difference of one unit is a defect.

## The shape

```
crate/
  src/lib.rs              the port
  src/<table>.rs          generated table data, if any
  tools/generate_<x>.py   generates the table; --check mode; formats its own output
  parity/oracle.c         the SHIPPED C bodies, compiled on the host
  parity/test_mutation.py plants mutations, requires the gate to fail
  tests/differential.rs   compiles + runs the oracle, compares element by element
```

The oracle is the deliverable. A port checked against hand-written expectations is
checked against itself.

## The oracle

Copy the shipped C function bodies **verbatim** into `parity/oracle.c`. Reproduce the
`static inline` bodies from the header when the header cannot be included without the
whole engine type graph, and say so at the top of the file. Two things make this
honest:

- A test that greps the oracle for verbatim lines of the shipped C
  (`"len = -1.0f / len;"`, `"*(ai++) = ..."`) catches a future edit that quietly
  swaps the oracle for a paraphrase. Include it.
- Only the AI/abi shims differ: libm functions and type declarations. The arithmetic
  must be the source's own text.

Emit values as C99 hex floats (`%a`), not decimal — `%f` loses exactly the low bits
the comparison exists to detect. Rust cannot parse `0x1.8p+0` directly, so the test
needs a small hex-float reader: split on `p`, parse the mantissa hex digits either
side of `.`, scale by `2^exponent`, then apply the sign.

Label each record (`name float <values>` / `name fixed <values>`) and drop the label
word when parsing. Bare scalars in the same stream (`perspNorm 1020`) have no label,
so accept both shapes rather than asserting on the presence of the label.

## Tolerance policy, per test and never global

| Class | Comparison |
|---|---|
| Identity, translate, scale, ortho constants, fixed-point conversion, normalise | **bit-exact** (`to_bits()` equality) |
| Rotate, perspective, look-at (call `sin`/`cos`/`sqrtf`) | within `1e-6` |

Last-bit agreement between two libm implementations is an implementation detail, not
a contract — but a *constant* matrix has no excuse for drifting. Classifying per test
keeps an exact operation from hiding inside a loose comparison. Report the differing
indices in the assertion message; `rust {a:e} vs C {e:e}` at index `[i][j]` is what
makes a 256-element failure readable.

## Exhaustive domain for table-driven functions

For something like `sins(u16)`, do not spot-check. Iterate **all 65536 inputs** and
compare against an oracle that emits:

- the total sum of the function across the domain — one divergent entry changes it;
- spot values stepping the domain, to pin quadrant and edge behaviour so two
  compensating errors cannot cancel in the aggregate.

The console sine table is symmetric, so both sums are exactly `0`. That is a real
property to *reproduce*, not a coincidence to lean on — assert equality against the
oracle's sum, not against the constant `0`, or the test stops measuring the oracle.

## Table transcription

Generate the table from the C, never type it:

- Record the source SHA-256 in the generated header so a changed table is visible.
- C stores entries as unsigned hex that the compiler narrows to `s16`; emit them
  **signed** (`value if value < 0x8000 else value - 0x10000`), because that is the
  value the function actually returns.
- Assert the entry count (`1024`) and abort otherwise.
- Format through `rustfmt --emit stdout` inside the generator. A hand-chosen row
  layout loses to rustfmt, and `--check` then permanently disagrees with
  `cargo fmt --check` depending on which runs second.

## Traps that produce a wrong port

**Fixed-point truncation.** C `(long)(x * 65536.0f)` truncates toward zero. Rust `as`
agrees; `f32::round` differs by one unit on negatives. Pin with values whose scaled
magnitude lands *between* integers (`-0.5/65536`, `1/65536`, exact `-1.5`) — evenly
dividing values never expose the difference.

**Deriving a value from the wrong place.** A projection's normalisation factor is
computed from `near+far` with a `<= 2.0` special case and a floor of `1`; it is *not*
extracted from the finished matrix. Extracting it from the matrix is the natural guess
and is wrong. Read the body.

**A sign that belongs to the maths.** Look-at negates the look vector
(`len = -1.0f/len`) because positive Z is behind the viewer, and writes the basis into
**columns**. A textbook forward×up basis drops the negation and transposes the
matrix; both compile and both are wrong.

**Swapping a truncated literal for the language constant.** `3.1415926` is one ULP
from `f32::consts::PI` (`0x40490fda` vs `0x40490fdb`). Keep the literal and
`#[allow(clippy::approx_constant)]` with the reason in a comment.

## Parallel-test race on the oracle binary

Rust runs tests as threads in one process. Naming the compiled oracle
`<name>-<pid>` makes concurrent tests race on one output file and fail with
`ExecutableFileBusy (Text file busy)` — which reads like a build defect.

Give each invocation a unique path: pid + an `AtomicUsize` counter + the thread id.

## Skips versus failures

- No C compiler present → print `SKIPPED: ... the C differential did not run` and
  return. A bare `cargo test` on a machine without a compiler stays green **without
  implying the comparison ran**.
- The oracle **fails to compile** → panic. That is a gate failure, not a skip; a
  broken oracle must never masquerade as an environment limitation.

## Mutation control

One mutation per numeric class, each anchored on text asserted to appear exactly once:

- fixed-point conversion offset by one unit
- identity diagonal perturbed
- translate written to the wrong row
- a sign removed from the maths
- a branch condition inverted

Restore the source and re-run after each, so a permanently-failing gate cannot be
mistaken for a working control. When a refactor renames the anchored text, re-point
the anchor — `anchor appeared 0 times, expected 1` means the control is working, not
that it should be removed.
