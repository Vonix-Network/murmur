---
name: linux-greeter-login-refused
description: Use when a Linux greeter refuses a correct password.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/linux-greeter-login-refused sha256:a6ffb36b32eb751c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Linux greeter refuses a correct password

A greeter saying "Invalid password" is NOT evidence the password is wrong. Four independent layers can produce it, and only one of them is the password.

## Order of elimination (cheapest decisive test first)

1. **Console login** — `Ctrl+Alt+F3`, log in as the user. If it succeeds, the password, hash, and account are proven good. Stop blaming the password. This single test reorders everything.
2. **Lockout** — `pam_faillock` denies a *correct* password during a lockout window and the greeter renders it as "Invalid password". This is the most common cause of "it refuses my password" and is invisible in the greeter UI.
3. **PAM stack** — test the greeter's exact service with a known password (below).
4. **Keymap / input** — X layout vs vconsole layout, caps/numlock LEDs.

## Prove lockout (authoritative, do this first)

```bash
sudo faillock --user <user>                      # shows failure tally
sudo journalctl -o short-iso | grep -Ei 'locked out|FAILED LOGIN|session opened for user'
```

Policy lives in `/etc/security/faillock.conf`. All-commented means compiled defaults: `deny=3`, `fail_interval=900`, `unlock_time=600`. Every attempt during a lock extends the wait, so a locked user who keeps retrying never gets in.

Clear it:

```bash
sudo faillock --user <user> --reset
# if --reset leaves a record, the tally file is authoritative:
sudo rm -f /var/run/faillock/<user>
```

The tally file lives in `/var/run/faillock/` (not `/var/log`) and is **zero-length when empty** — a 0-byte file is a clean record, not evidence of failures. Read it with `faillock --user`, not `cat`.

## Prove the PAM stack independently

Build a 60-line probe (conversation function returns a supplied password to `PAM_PROMPT_ECHO_OFF`) and run it against the greeter's own service name:

```bash
gcc -O1 -o /tmp/pamprobe pamprobe.c -lpam
sudo /tmp/pamprobe lightdm <user> '<known-good-password>'   # exit 0 = stack healthy
sudo /tmp/pamprobe login   <user> '<known-good-password>'   # control
```

Always test a **throwaway user** (`useradd`, random password) rather than the owner's account, so no real secret is handled. Delete it with `userdel -r` afterwards.

A probe returning `Authentication failure(7)` for a *wrong* password is the healthy signal — it proves the stack is reachable and discriminating, not silently broken.

## Prove the greeter end-to-end (the decisive test)

The probe bypasses the greeter. To test the real UI, point it at a throwaway account and drive it:

```bash
ST=/var/lib/lightdm/.cache/slick-greeter/state   # sddm: /var/lib/sddm/state.conf
sudo cp $ST /root/slick-state.bak
printf '[greeter]\nlast-user=<throwaway>\n' | sudo tee $ST
sudo systemctl restart lightdm

sudo chvt 7 && sleep 3
WIN=$(sudo env DISPLAY=:0 XAUTHORITY=/run/lightdm/root/:0 xdotool search --onlyvisible --class slick-greeter | head -1)
sudo env DISPLAY=:0 XAUTHORITY=/run/lightdm/root/:0 xdotool type --window $WIN --delay 60 -- '<pw>'
sudo env DISPLAY=:0 XAUTHORITY=/run/lightdm/root/:0 xdotool key --window $WIN Return
sudo tail -n +$((N+1)) /var/log/lightdm/lightdm.log
```

`Authentication complete with return value 0: Success` + `User ... authorized` + `Running command /etc/lightdm/Xsession` proves greeter, X keymap, and PAM are all healthy. Only then is the password itself suspect.

## Reading the screen (don't infer it)

```bash
sudo chvt 7 && sleep 2
sudo env DISPLAY=:0 XAUTHORITY=/run/lightdm/root/:0 import -window root /tmp/g.png
sudo chvt 3          # restore the SSH user's VT afterwards
```

A 265-byte PNG means you captured the wrong VT (blank) — the greeter lives on its own VT (usually 7). Use `sudo fgconsole` to see which VT is active. Pass the PNG to a vision model; the greeter's own "Invalid password" text and the selected-user header are the ground truth.

## Pitfalls

- **Don't trust `--reset` alone.** Verify with `faillock --user` AND check the tally file is 0 bytes.
- **`/proc/<greeter-pid>/environ` is unreadable** by a non-root SSH user even with sudo on some setups; read it as root or skip it.
- **`xset`/`xwininfo`/`xinput` may be missing** on minimal Arch/CachyOS installs; `import`, `magick`, `scrot`, `xdotool`, `setxkbmap`, `xkbcli` are the usual present set. `pacman -S xdotool` when needed.
- **Restarting the DM kills X sessions.** Confirm with `loginctl list-sessions` that no user GUI session is active before restarting, and say so before doing it.
- **Restore greeter state** (`last-user`) and delete the throwaway user, its home, its `/var/run/faillock/<user>` file, and any saved password file before reporting done.
- **Leftover faillock files** for deleted users linger in `/var/run/faillock/` owned by the old uid; remove them.
- **fish is the default shell on CachyOS** — `VAR=value cmd` and `$()` heredocs fail. Wrap remote scripts as `ssh host 'bash -s' <<'REMOTE' ... REMOTE`.

## Autologin (lightdm)

When the owner just wants no password prompt, autologin is a two-part change — the config alone is not enough:

1. **`autologin` group must exist and contain the user.** `/etc/pam.d/lightdm-autologin` runs `pam_succeed_if.so user ingroup autologin`; without the group, autologin silently falls back to the greeter.
2. **Drop-in config**, so rollback is one file:

```bash
sudo groupadd -r autologin && sudo gpasswd -a <user> autologin
sudo install -d -m 755 /etc/lightdm/lightdm.conf.d
sudo tee /etc/lightdm/lightdm.conf.d/50-autologin.conf >/dev/null <<'CONF'
[Seat:*]
autologin-user=<user>
autologin-user-timeout=0
autologin-session=openbox
CONF
sudo systemctl restart lightdm
```

Verify from the log — this exact sequence is the proof, not the config file:

```text
Session pid=N: Started with service 'lightdm-autologin', username '<user>'
Authentication complete with return value 0: Success
Running command /etc/lightdm/Xsession /usr/bin/openbox-session
```

Then confirm `pgrep -c slick-greeter` returns **0** (no greeter) and `loginctl` shows an `x11` session `Active=yes`.

`lightdm.conf.d/*.conf` loads **before** `lightdm.conf`, and both load, so a drop-in does not need to replace the main file. Back up `lightdm.conf` anyway.

**Security note to state plainly:** autologin removes the boot password prompt, so physical access equals desktop access. On a box with no screen locker installed (`light-locker`, `xscreensaver`, `i3lock`, `xsecurelock`) there is also no lock after idle. Say this once, then do what the owner asked.

**A bare openbox desktop screenshots as a 265-byte blank PNG** — that is a real empty desktop (no panel, no wallpaper), not a failed capture. Confirm liveness with `pgrep openbox`, an `Active=yes` x11 session, and the window list, not with the image.

## Durable prevention (offer, don't apply unilaterally)
On a single-user desktop, `deny=3 / unlock_time=600` hides a correct password for 10 minutes per mistake. A bounded relaxation is a security-relevant config change — offer it as an explicit option rather than editing `/etc/security/faillock.conf` during a repair:

```
deny = 10
fail_interval = 900
unlock_time = 60
```
