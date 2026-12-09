# Markdown renderer security review

Use this reference for a file-backed Markdown renderer that emits HTML and may normalize custom directives before parsing.

## Procedure

1. Identify the actual production render path and all directive/preprocessing steps. Prefer keeping source Markdown intact through parsing; sanitizing the final page shell can destroy legitimate controls and SVG icons.
2. Define the boundary explicitly:
   - preserve fenced code, indented code, and inline code spans through the Markdown parser's normal escaping;
   - preserve Markdown autolinks such as `<https://example.com>` and ordinary comparison prose such as `a < b > c`;
   - neutralize every source raw-HTML event, including tags whose attributes or closing `>` span physical lines or occur inside nested-list continuation lines;
   - preserve only exact renderer-generated directive fragments, never source-provided raw tags.
3. Prefer a parser-event filter after directive normalization: map every `Event::Html`/`Event::InlineHtml` that is not an exact known generated directive fragment to `Event::Text`, allowing pulldown-cmark to escape it. This avoids both multiline/nested-list bypasses and heuristic content loss. If a pre-parse pass is unavoidable, make it whole-document and stateful, never a per-line regex; test unmatched backticks, `<<` reformation, autolinks, and indented/list continuation semantics explicitly. Make generated fragments non-forgeable in practice: neutralize the exact internal marker/tag spellings in author input before parsing, restore only exact generated tags afterward, and never use a global attribute/comment replacement that can delete prose or code.
4. Normalize links independently of raw HTML handling. Reject dangerous schemes case-insensitively, tolerate surrounding whitespace, reject backslash-based alternate URL spellings, and preserve only explicitly allowed internal/relative forms.
5. Normalize Markdown images independently. Permit local-relative paths only unless the product has a separately reviewed allowlist. Neutralize protocol-relative URLs and every explicit scheme, including `http`, `https`, `data`, `vbscript`, mixed-case, and whitespace-obfuscated forms. Do not allow `data:image/svg+xml` merely because the browser CSP currently blocks it.
6. Add adversarial tests through the production render function, not only helper tests. Include:
   - single-line and multiline `<script>`, `<img>`, `<iframe>`, `<svg>`, `<style>`, and `<meta>` tags, including tags in nested-list continuation lines;
   - fenced, indented, and inline code containing angle brackets, plus unmatched backticks;
   - autolinks, comparisons, generic type-like text, ordinary `<` prose, and `<<` reformation payloads;
   - mixed-case and whitespace-padded link schemes, backslashes, protocol-relative links;
   - image schemes `http(s)`, `//`, `data`, `vbscript`, and mixed-case variants;
   - serialized search/index JSON containing `</script>`-shaped titles or summaries.
   Assert both the forbidden output and preserved content. A test that only checks absence can pass while the sanitizer silently deletes documentation.
7. Prove the tests are non-inert when the fix is material: run the focused adversarial test against the predecessor or a disposable reverted copy, require the named assertion to fail, restore the candidate, and require it to pass. Keep the negative-control tree separate from any independent review tree.
8. Render the complete corpus with the exact candidate. Record loaded pages, problems, written pages, and retired/skipped pages. Scan generated article content for remote image sources, frames, scripts, and dangerous raw tags; scan the trusted shell separately because it may intentionally contain inline theme scripts, forms, inputs, buttons, and SVG icons. Do not classify generated shell markup as corpus injection. Exercise the empty and draft-only corpus paths through the actual HTTP handlers and require a wiki-scoped 503 rather than a healthy empty shell or a process-wide crash.
9. Recheck the candidate tree after rendering and testing. Keep output directories and Python caches outside the candidate; use `PYTHONPYCACHEPREFIX` for `py_compile`, and treat any reviewer-created cache or source mutation as candidate drift requiring a fresh pin and review.

## Acceptance evidence

Record the exact candidate commit, sanitizer tests, corpus-render counts, focused scan scope, and hashes/paths of the render log and any adversarial probe. Separate verified facts from properties not exercised by string tests, such as browser parsing quirks, CSP headers, URL rewriting by intermediaries, or rendered visual behavior. A clean source scan is not proof that the live route serves the same artifact; probe the served route separately when deployment is in scope.

## Common pitfalls

- Do not strip every `<` character: it destroys autolinks, comparisons, generic type text, and code. Classify tag-shaped input while preserving prose for the Markdown parser.
- Do not strip tags only when `<` and `>` occur on the same line: multiline attributes, tag endings, and nested-list continuation lines are valid raw HTML input. Prefer parser-event escaping over an ad hoc pre-stripper.
- Do not keep parser state for backtick runs or infer HTML from `<` heuristics unless a parent-authored test proves unmatched backticks, `<<` reformation, and every Markdown indentation context; a sticky state or one-pass rewrite can both leak tags and delete valid documentation.
- Do not rely on CSP as the sanitizer contract: CSP does not make malformed HTML, frames, forms, metadata refreshes, DOM clobbering, or reused renderer output safe.
- Do not scan the entire generated HTML for `<script>` or `<img>` and call it corpus injection: trusted shell assets may legitimately contain those elements. Scope the scan to the article/body region and separately audit shell allowlists.
- Do not infer complete icon coverage from a successful refresh count. Compare the discovered reference set, manifest entries, published pages, and unresolved pages mechanically.
- Treat generated Markdown control syntax as a real parser boundary: accept closing frontmatter fences with trailing spaces/tabs, reject non-boundary lookalikes such as `----`, and add fixtures for both so malformed metadata cannot silently demote or rewrite a page.
