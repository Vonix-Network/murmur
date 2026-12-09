# Tecton admin TUI (Charmbracelet gum)

## Run
```bash
sudo python3 /root/DEV/tectonic-agents/scripts/tecton-tui.py
sudo python3 scripts/tecton-tui.py --no-overview
```

## UX contract
- **Preferred UI:** Charmbracelet [gum](https://github.com/charmbracelet/gum) (owner preference: Charms CLI).
- **Installed on box:** `/usr/local/bin/gum` (v0.17+).
- **Primitives in `scripts/tecton-tui.py`:** `_gum_ok`, `_menu` (choose+label-delimiter), `_choose` (filter), `_prompt` / `_prompt_password`, `_confirm`, `print_table` / `_pick_from_rows`, `_style`/`_header`.
- **Fallback:** numbered menus + `input`/`getpass` when gum missing or no `/dev/tty` (CI, pipes, non-interactive).
- **Do not** introduce textual/rich/curses unless the owner asks.
- Business logic stays in Python menus wrapping `tecton-admin.py` DB helpers; gum is presentation only.
- Destructive actions still require explicit confirm (gum confirm or type `YES`).
- Never print env/DB credential values; SMTP/API key prompts are masked only.

## Scope correction: gum is not the same as a Charm Land application

`gum` is a Charmbracelet CLI component toolkit. It can improve a Python script's
individual prompts, but a gum-backed Python script is **not** a true Charm Land
TUI in the sense the owner requested. If the owner says the result does not look
like https://charm.land/, do not defend the implementation: rebuild the TUI as a
real Go Charm application using Bubble Tea + Lip Gloss (and Bubble components as
appropriate), with an actual rendered model/view and keyboard navigation.

Acceptance is visual and behavioral, not merely compilation:
- launch it in a real PTY and confirm the initial view visibly renders selectable
  controls; an empty header/cursor screen is a failure;
- verify arrows/j/k, Enter, Esc/q, resize, and destructive-action confirmation;
- capture a PTY screenshot or transcript as evidence;
- retain the Python admin/DB operations behind a safe, explicit boundary or port
  the required operations to Go without exposing credential values.
