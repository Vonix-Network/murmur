# SSH access into the local CachyOS box

Use when the owner wants to log into the workstation that runs the Hermes gateway
and Jarvis dashboard (from his Windows laptop, a phone, or another machine).

## Verify the server side before asking for anything

```bash
systemctl is-active sshd
ss -ltnp | grep ':22 '
sudo sshd -T | grep -iE '^(port|permitrootlogin|passwordauthentication|pubkeyauthentication|strictmodes|authorizedkeysfile)'
sudo ufw status
ls /etc/ssh/ssh_host_*_key.pub     # present => no host-key-change scare
```

`PasswordAuthentication yes` plus a known account password is the fastest path —
the owner can log in immediately with no key exchange, and the key can be
installed afterwards from this side. Offer that first when he only wants in.

## Accepting a public key

Validate before touching `authorized_keys`. A key pasted from chat may be
truncated, line-wrapped, or carry a smart-quote:

```bash
ssh-keygen -l -f newkey.pub    # must print '<bits> SHA256:<fp> <comment> (<TYPE>)'
```

Install idempotently, backing up first, appending never overwriting:

```bash
cd ~/.ssh && cp -a authorized_keys authorized_keys.bak-$(date -u +%Y%m%dT%H%M%SZ)
NEWFP=$(ssh-keygen -l -f newkey.pub | awk '{print $2}')
ssh-keygen -l -f authorized_keys | awk '{print $2}' | grep -qx "$NEWFP" \
  || cat newkey.pub >> authorized_keys
```

Appending matters: the owner usually already has one working key, and replacing
the file locks him out of the path that currently works.

### StrictModes is the silent failure

With `StrictModes yes` (the default) sshd **ignores the key file entirely** — no
error, no log line on the client — when the ownership or modes are loose. Check
all three, not just the file:

```bash
stat -c '%a %U:%G %n' ~ ~/.ssh ~/.ssh/authorized_keys
# home 700 or 750, .ssh 700, authorized_keys 600, all owned by the login user
```

No sshd restart is needed — `AuthorizedKeysFile` is read per connection.

### Never accept the private key

The file **without** `.pub` is the private key. If it is ever pasted into chat,
stop and require rotation; it cannot be un-leaked by deleting the message.

## Making it short: `ssh cache`

The owner types minimally (one-handed), so hand him a two-line `~/.ssh/config`
block rather than a full `ssh user@ip` command.

```powershell
$dir = "$env:USERPROFILE\.ssh"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Add-Content -Path "$dir\config" -Value @"

Host cache
    HostName <lan-ip>
    User <login-user>
    IdentityFile ~/.ssh/id_ed25519

Host cache-mdns
    HostName <hostname>.local
    User <login-user>
    IdentityFile ~/.ssh/id_ed25519
"@
```

`Add-Content` appends, so re-running is harmless and will not clobber existing
hosts. Verify what the alias resolves to without connecting:

```powershell
ssh -G cache | Select-String "hostname|user|identityfile"
```

## A hardcoded LAN IP rots — offer the durable handle

Check before promising an address is stable:

```bash
nmcli -t -f ipv4.method,ipv4.addresses connection show <active-connection>
```

`ipv4.method: auto` means DHCP, so the address changes eventually and a config
file pinned to it silently breaks. Two better handles, cheapest first:

1. **mDNS name** — if `avahi-daemon` is active the box already answers
   `<hostname>.local`. Confirm it resolves over **IPv4**, not only the link-local
   IPv6 that `getent hosts` may return first:
   `avahi-resolve -4 -n <hostname>.local`
2. **Router DHCP reservation** — bind the MAC to a fixed address. Cleanest, and
   it needs no change on this box.

Setting a static IP on the box is the last resort: it interrupts the network the
agent itself is reachable through.

## Reachability boundary

LAN only. Port 22 on a home connection must not be exposed to the internet — that
wants a tunnel or VPN with identity in front of it. Say so when the owner asks
about "access from anywhere".

## Orient the owner on direction

"Give you my key for SSH access" is ambiguous. A key added here lets the **owner**
log into **this** box; it grants the agent nothing it does not already have (it
runs here as the login user). The reverse — reaching into his Windows laptop —
is a different setup (sshd on Windows or a reverse tunnel). State which direction
was built.
