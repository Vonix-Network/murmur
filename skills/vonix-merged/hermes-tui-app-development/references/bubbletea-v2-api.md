# Bubble Tea v2 API surface

v2 moved import paths off GitHub to the `charm.land` vanity domain and changed
several signatures from v1. Code written against v1 will not compile. Verify
against the installed module, not memory:

```
MOD=$(go env GOMODCACHE)/charm.land/bubbletea/v2@<version>
grep -n "type Model interface" -A 12 $MOD/tea.go
grep -n "type View struct" -A 8 $MOD/tea.go
grep -n "type Key struct" -A 40 $MOD/key.go
```

## Modules and minimum Go

```bash
go get charm.land/bubbletea/v2@latest \
       charm.land/bubbles/v2@latest \
       charm.land/lipgloss/v2@latest
```

- v2 requires Go 1.25+. Check `go.mod` of the module, not the docs page.
- `bubbles/v2` components live at `charm.land/bubbles/v2/<component>`
  (textinput, list, table, spinner, progress, viewport, filepicker).
- Adding a component pulls transitive deps; run `go mod tidy` after importing.

## Model interface

```go
type Model interface {
    Init() Cmd
    Update(Msg) (Model, Cmd)
    View() View      // NOT string — this is the v1→v2 break
}
```

- `type Msg = uv.Event` (an alias, not a local interface).
- `type Cmd func() Msg`.
- `Init` returns nil when there is no initial command.

## View

`View()` returns a `tea.View` struct whose rendered text is the `.Content`
string field. Build it with the helper and set options on the struct:

```go
func (m *Model) View() tea.View {
    v := tea.NewView(body)   // body is a styled string
    v.AltScreen = true
    return v
}
```

To read rendered output in a test, use `.Content` — there is no `.String()`:

```go
out := app.View().Content
```

Other useful fields on `View`: `MouseMode`, `ReportFocus`,
`DisableBracketedPasteMode`, `KeyboardEnhancements`, `OnMouse`.

## Keys

`tea.KeyPressMsg` is the message type; `tea.Key` is the underlying struct.

| Field | Meaning |
|---|---|
| `Text` | printable characters received |
| `Code` | the key, e.g. `tea.KeyEnter`, `tea.KeyTab`, `tea.KeyEscape`, `tea.KeyUp`, `'a'` |
| `Mod` | `tea.ModCtrl`, `tea.ModAlt`, … |
| `ShiftedCode` / `BaseCode` | shifted/base-layout codes (Kitty protocol / Windows console only) |
| `IsRepeat` | key held down (Kitty protocol only) |

Match with `.String()` for readability, or construct explicitly in tests:

```go
// match in Update
tea.KeyPressMsg{}  // received as msg; use msg.String()

// construct in tests
tea.KeyPressMsg{Code: tea.KeyEnter}
tea.KeyPressMsg{Code: tea.KeyEscape}
tea.KeyPressMsg{Code: 'c', Mod: tea.ModCtrl}
tea.KeyPressMsg{Code: 'a'}   // plain rune
```

Bare digits/runes set `Code` directly; special keys use the `tea.Key*`
constants. Build a small `press(model, key)` helper rather than typing emulation.

## Program options

```go
tea.NewProgram(model, tea.WithContext(ctx))
```

Useful options: `WithContext`, `WithInput`, `WithOutput`, `WithFPS`,
`WithWindowSize`, `WithColorProfile`, `WithoutSignalHandler`,
`WithoutCatchPanics`, `WithFilter`.

`AltScreen` is set per-View, not as a program option. Quit with
`tea.Quit` (a `Msg`) returned as a command result.

## Testing pattern

Drive the model with no TTY. Keep the root model behind a pointer and re-assign
it after each update so a value-typed model stays in sync:

```go
m, _ := app.Update(tea.WindowSizeMsg{Width: 100, Height: 30})
if returned, ok := m.(*App); ok { *app = *returned }
```

Cover: initial screen, resize (including a degenerate 10x3), every screen
renders non-empty `.Content`, quit keys, and each form/CRUD path persisting
through the real store (reopen and re-read).

## Runtime harness

A TUI without a terminal errors with `could not open /dev/tty` — correct, not a
bug. For a boot smoke test under a real PTY:

```bash
timeout 12 script -qec "path/to/app" /dev/null > out.txt 2>&1 || true
sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g; s/\x1b[()][A-Z0-9]//g; s/\r//g' out.txt | grep -v '^$'
```

Then grep for `panic` to prove a clean boot. Do NOT rely on piping keystrokes
into the binary under `script` — the framework's input reader does not reliably
consume scripted stdin; test logic through the model instead.
