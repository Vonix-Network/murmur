# A credential store the console can write

For provider API keys, speech-engine keys, webhook secrets — anything an operator
would otherwise `export` in a shell. This is the shape that stays safe while being
writable from a browser, and it exists because the alternative is a product defect.

## Why it is not optional

If the only way to set a key is an environment variable, then every deployment step
is: leave the product, find a shell, edit a unit file or export a variable, restart
the process, come back. The owner does not experience that as configuration; they
experience it as the product not being finished. **Any setting the product needs to
function must be settable where the product is used.** Environment variables remain
the right lane for headless automation and for a service unit, but they must not be
the only lane.

## Invariants

- **Never return a value.** Reads report `{name, present}` — and optionally
  `from_env` — and nothing else. A caller needs presence to render a form and needs
  nothing more. Assert it: serialize the save *and* the list response in a test and
  fail if the plaintext appears in either. Prove the assertion bites by temporarily
  echoing the value back and watching that test fail; a leak test that cannot fail is
  decoration.
- **Validate the name, not just the value.** Accept only environment-variable shape
  (leading upper-case letter, then `A-Z0-9_`, bounded length). Without that rule the
  route becomes a way to write arbitrary process environment — `LD_PRELOAD`, `PATH`,
  `HOME` — which is a privilege escalation dressed as a settings page.
- **Persist before applying.** Write the file, and only then mutate process state. A
  failed write that has already changed the environment leaves the process running a
  key the file does not have, so a restart silently reverts the owner's last action.
  Roll back the in-memory value on write failure.
- **One coherent precedence rule, held across restarts.** Pick one — either the
  exported variable wins or the saved value does, never an implicit mix. The newest
  explicit action is the defensible choice: the owner just typed it, it is what the
  console displays, and it was applied on save, so letting the environment win after a
  restart silently undoes them. Apply the same rule at load time and at save time, and
  label which one is in force in the UI (`set here` / `set by environment`).
- **Clearing means deleting,** not storing an empty string, or `present` starts lying.
  Remove from file and process together; if the value came from the environment,
  removing the saved copy must not blank the operator's variable for the whole session.
- **Write atomically and `0600`.** Sibling temp file, restrict mode, rename. The file
  holds live credentials; treat it like the account store.
- **Reject names it does not own on read.** A state file that somehow contains a
  malformed name is filtered when loading, never applied to the environment.

## Applying without a restart

Saving a key must take effect immediately, or the UI is just a fancy editor for a file
the process will not read until someone restarts it.

- The consumer has to resolve the credential **per call** (read the variable when
  building the request), not once at construction. If it is captured in a struct at
  startup, a live apply cannot work and the honest options are a restart or a
  swappable handle — decide which before promising "applies immediately".
- Verify by saving through the API and then making the real call, not by reading the
  file back. File-on-disk equality proves storage, not effect.

## UI shape that does not mislead

- One row per known name, always rendered, including unset ones — an empty field is
  how you learn the provider can be configured at all.
- Mark the row the running route actually uses (`route in use`); a console listing
  five keys with no indication of which one matters is a guessing game.
- The input is write-only and starts empty with `enter a new value to replace it` when
  a value exists. Pre-filling with dots invites the user to "edit" a secret the browser
  does not have.
- State presence beside the field, save inline, and confirm with the new state rather
  than a generic toast.
- Surface the store's own refusal wording (`bad_credential_name`, `too_large`,
  `store_failed`) so the operator knows which rule they hit instead of "save failed".

## Test matrix

| Case | Expect |
|---|---|
| save through the route | 200, value absent from the response |
| list after save | name present, `present: true`, value absent |
| process state after save | consumer resolves the value |
| reopen the store | value still applied (precedence survives restart) |
| clear | gone from file and from process |
| name `../evil`, `lowercase`, `WITH-DASH` | 400 each |
| value larger than the cap | 413 |
| state file containing a bad name | that name not applied |
