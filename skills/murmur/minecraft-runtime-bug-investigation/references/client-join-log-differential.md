# Client join-log differential triage

Use this reference when one modded client reports `Joining World` or a freeze while another client reaches the same server successfully.

## Evidence boundary

A client log proves client-side lifecycle progress only. A username in launch arguments or a `Setting user` line does not prove that the server accepted the player. Require the server log for the same time window and exact player:

- join/login accepted;
- dimension/player-state handoff;
- later disconnect, timeout, watchdog, or continued presence.

If the server shows the player joined and the client reaches dimension initialization, `ClientPlayerNetworkEvent$LoggedInEvent`, server-config receipt, and advancement receipt, move the investigation from connection failure to a post-login client/render/packet stall.

## Deterministic mod-file comparison

Do not accept “same version” from filenames copied by hand or user recollection. Extract Forge discovery lines from both logs and compare the exact artifacts:

```python
from pathlib import Path
import re

DISCOVERED = re.compile(
    r"Found mod file (.+?) of type "
    r"(MOD|LIBRARY|LANGPROVIDER|GAMELIBRARY)"
)

def discovered(path):
    result = set()
    for line in Path(path).read_text(errors="replace").replace("\\r", "").splitlines():
        match = DISCOVERED.search(line)
        if match:
            result.add(match.group(1))
    return result

working = discovered("working/latest.log")
failing = discovered("failing/latest.log")
print("common:", len(working & failing))
print("only in working:")
for item in sorted(working - failing, key=str.lower):
    print(item)
print("only in failing:")
for item in sorted(failing - working, key=str.lower):
    print(item)
```

Then separately compare the exact JAR SHA-256 when the files are available. A matching source tree or Mixin surface does not prove the loaded artifact, metadata version, config, or server copy is identical.

## Handshake and registry checks

Capture both Forge mismatch directions:

- `Server has additional mods ...`
- `Client has mods that are missing on server ...`

For common/server companions, a client-side copy with no corresponding server-side loaded mod is a deployment mismatch even if the client can continue because compatibility checking is disabled or permissive. Verify the server runtime mod list after restart; a JAR merely present in a directory is not proof that Forge loaded it.

Group `Registry ... Found a missing id from the world ...` entries by namespace. They indicate registry/pack/world parity risk, but are not automatically the cause of a join stall. If the same entries occur in both a working and failing log, they are not the strongest explanation for a player-specific failure.

## Post-login differential analysis

After the last shared lifecycle marker, compare only new warnings/errors:

- a failing-only unknown custom-packet identifier is a compatibility candidate;
- verify which server mod advertises/sends it and whether the client has the required side component;
- do not call the warning causal unless the client stops processing afterward or a controlled test removes it;
- common JEI/config/resource warnings are background findings unless they correlate with the stall in only the failing path.

A client log that continues with background version checks after its last Render-thread event may still have a blocked render thread. It is not proof of a healthy user path.

## Minimal evidence request for a confirmed server-side join

Request, for one reproduction:

1. server `latest.log` and `debug.log` around the exact timestamp;
2. the client's complete `latest.log` from launch through forced close or recovery;
3. whether the server still lists the player while the screen is frozen;
4. a client Java thread dump captured during the freeze, if the server retains the player;
5. exact filenames and SHA-256 hashes for the differing companion JARs.

Do not delete player data, world data, or the whole client instance as a first response. Use an isolated A/B copy with the same player/world and change one artifact or packet-path variable at a time.
