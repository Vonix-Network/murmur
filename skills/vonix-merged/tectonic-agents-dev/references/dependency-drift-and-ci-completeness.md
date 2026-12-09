# Dependency drift and CI completeness

Use when a suite is unexpectedly green, a collection error aborts a job, or a
dependency announces a major version. The failure mode is a suite that *looks*
merely not-green while actually running nothing.

## The two independent defects

These co-occur and must be checked separately:

1. **Import-time API drift** — upstream moved or renamed a module/class. The
   importing module fails at collection, so pytest aborts the *entire* job and
   every other test in it is skipped.
2. **CI install gap** — the job never installed the dependency, so the drift is
   never exercised locally and the job keeps reporting a boring-looking error.

Neither is visible from the test summary alone, because no tests ran.

## Diagnostic order

```bash
# 1. Does every test module collect?
python3 -m pytest -q --co

# 2. What does each source file import from third-party roots?
grep -rnE "from (mcp|fastapi|uvicorn|httpx)\." --include=*.py . \
  | grep -v __pycache__ | grep -v '/\.venv/'

# 3. What does CI install, and what is the declared range?
grep -nE "pip install" .github/workflows/ci.yml
grep -rn "dependencies" -A12 */pyproject.toml
```

Reconcile 2 against 3. Any imported package absent from the install line is
defect (2). Any package whose declared range excludes the version in play is
part of defect (1).

## Compatibility shim over hard pin

When an upstream renames a module path, a dual-major shim keeps both lines
working and lets the pin widen honestly:

```python
try:  # dependency >= N renamed the class and moved the module path
    from pkg.server.newplace import NewClass as OldName
except ImportError:  # older major line — keep both working
    from pkg.server.oldplace import OldName
```

Widen the declared range only *after* the shim is in and the suite is green on
the newer version. Widening first, or shimming to silence a failure without
rerunning, converts a visible break into an invisible one.

## Return-shape drift in test helpers

A major bump can change a call's *return type* without changing its name. When a
helper previously returned a subscriptable sequence and now returns a model
object, normalize in **one** place and route every call site through it:

```python
def _tool_result(result):
    """Normalize a call return across major lines.

    Older line returns a subscriptable sequence of content blocks; newer returns
    a model exposing `.content`. Callers only need the first text block, so
    collapse both shapes here instead of at every call site.
    """
    content = getattr(result, "content", result)
    if isinstance(content, (list, tuple)):
        return content[0]
    return content
```

Then assert zero raw index accesses remain before trusting the run:

```bash
python3 - <<'PY'
import pathlib
p = pathlib.Path("tests/test_the_module.py")
s = p.read_text()
print("remaining raw [0].text:", s.count("[0].text"))
print("normalizer call sites:", s.count("_tool_result("))
PY
```

## Pitfalls

- A narrow pin (`>=x,<x+1`) presented as good hygiene may be concealing real
  failures. Removing it and rerunning is the only way to know which it is.
- Fixing the import and declaring victory without rerunning leaves the
  return-shape failures undiscovered — the import was only the first layer.
- Adding a dependency to CI without a bounded range trades a missing-package
  abort for a future surprise major-bump abort.
- `py_compile`-only gates pass on code that cannot import at runtime; they
  prove syntax, never that a module loads.
