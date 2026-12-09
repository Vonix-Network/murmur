# Reading live client state: probe mod first, debugger attach second

Level-2 and level-3 gates need values that only exist inside the running client: a camera transform, a
synced accessor, a component's internal float. Two ways in — a probe mod inside the JVM, or a debugger
attached from outside (JDWP + JDI). **The probe mod is the first choice.** This file covers when the
debugger is defensible, the JDI recipes that actually work, and the failure modes that eat a session
if you meet them one at a time.

## Which instrument

| | In-JVM probe mod | Debugger attach (JDWP/JDI) |
|---|---|---|
| Setup cost | ModDevGradle project, one class, `runClient` | launch flag + ~200 lines |
| Reads private fields | reflection, trivially | field reads, but see below |
| Calls methods on live objects | yes, natively | blocked on a running thread |
| Needs the source repo | yes (or a throwaway project) | no — works on shipping jars |
| Works on a production instance | no | yes |
| Emits deterministic markers | yes | yes, with care |

Choose the debugger **only** when you cannot build against the mod (shipping ARR jar, no build
scaffold, or you need to know which of two class copies is live). Otherwise the probe mod wins on
`invokeMethod` alone.

The debugger also pays a hidden cost: its failure modes are individually plausible and arrive in
sequence, so a session can be spent turning a working-but-wrong read into a working one and never
reaching the measurement. Time-box it. If two instrument rewrites have not produced a value that
moves in a state that must move it, switch to the probe mod.

## JDI recipes that work

Attach — the client must be launched with the agent, `suspend=n`:

```
-agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=127.0.0.1:5005
```

```java
AttachingConnector conn = null;
for (AttachingConnector c : Bootstrap.virtualMachineManager().attachingConnectors())
    if (c.name().equals("com.sun.jdi.SocketAttach")) conn = c;
Map<String, Connector.Argument> args = conn.defaultArguments();
args.get("hostname").setValue("127.0.0.1");
args.get("port").setValue("5005");
args.get("timeout").setValue("20000");
VirtualMachine vm = conn.attach(args);
```

Run it with a JDK (`java -cp` on compiled classes); `javap`/`javac` come from the same JDK and may not
be the one the game runs on.

**Resolve the singleton through a static field, not through a method.** `Minecraft.instance` is a
static field, so:

```java
ClassType mc = /* from vm.classesByName("net.minecraft.client.Minecraft") */;
ObjectReference inst = (ObjectReference) mc.getValue(mc.fieldByName("instance"));
```

Then walk plain fields: `inst` → `player` → `vehicle` → `vehicle` … until null. `Entity.vehicle` is a
private field, readable without suspension.

**Reading a list.** A `List<X>` field is an `ArrayList`; the elements live in `elementData`, not in the
field itself:

```java
ObjectReference list = readObj(owner, "components");
Value ad = list.getValue(list.referenceType().fieldByName("elementData"));
for (Value e : ((ArrayReference) ad).getValues())
    if (e instanceof ObjectReference && name(e).endsWith("TheComponent")) return (ObjectReference) e;
```

A `Map` is not enumerable this way — walk the internal node table, or prefer a list-shaped field.

**Which entity is the camera using?** Read `Minecraft.cameraEntity` and compare its `uniqueID()` with
`player`. In third person while riding they are usually the same object, but a mod may swap it, and the
answer decides whether a camera-path guard that tests `entity.getVehicle()` will see the mount at all.

## Failure modes, in the order they appear

- **`invokeMethod` throws `IncompatibleThreadStateException`.** Calling into a live thread requires that
  thread suspended; suspending the render thread to poll at 10 Hz wrecks the client. This is the
  structural reason to prefer field reads (or a probe mod) and it is not a fixable bug — design around
  it.
- **`VirtualMachine.instancesOf(String)` may not exist** on the JDI build in use (it is behind
  `canGetInstanceInfo`). Prefer a static singleton field.
- **`classesByName` can return the class from a loader whose copy is not the live one.** Modded classes
  load through the mod launcher's transforming loader; read the loader identity
  (`ct.classLoader().referenceType().name()` + `uniqueID()`) and confirm you have one `ClassType`, not
  a bootstrap placeholder that reads zeros forever.
- **A static read that always returns 0 has told you nothing yet.** Go to the positive control before
  interpreting it.
- **A field can be live and still be the wrong field for the state you are in.** Locate the write sites
  before interpreting the value (disassemble the class and read which branch reaches each `putfield`),
  then evaluate that branch predicate on the live object — a nullable engine/component field is usually
  the switch. Reaching the wrong branch produces a perfectly stable `0.000` and looks like a mod defect.

## Positive control — the test that makes a debugger read trustworthy

Because a stale or wrong-copy read returns a plausible constant, prove the path observes real values
before measuring anything. Round trip:

```java
System.out.println("before      : " + show(cam, roll));          // 0.0000
cam.setValue(roll, vm.mirrorOf(45.0f));
System.out.println("after write : " + show(cam, roll));          // 45.0000 -> path sees non-zero
Thread.sleep(600);
System.out.println("after 600ms : " + show(cam, roll));          // 0.0000   -> mod recomputed it
cam.setValue(roll, vm.mirrorOf(0.0f));
```

Three claims fall out of one run: the field is the live one, non-zero values are observable, and the
mod actively writes it every frame (so a zero is the mod's opinion, not a dead read). Only a disposable
headless test client is acceptable for this — never a user's session, and restore the value.

Where a write is not safe, the weaker control is two states that must differ (at rest vs mid-action)
with the value required to move.

## Cheapest probe-mod build: plain `javac`, no Gradle (NeoForge 1.21.x)

You do not need a ModDevGradle project to run a probe mod. Compile one class against the
production instance's own jars and drop the result into `instance/mods` — no Gradle, no NeoForm
decompile, no scaffold. Whole loop is a few minutes.

```sh
# 1. classpath: BOTH version jsons, then the two jars the json list omits
CP=$(python3 - <<'PY'
import json, os
out = []
for v in ('<mc>', 'neoforge-<ver>'):
    j = json.load(open(f'instance/versions/{v}/{v}.json'))
    for lib in j.get('libraries', []):
        p = (lib.get('downloads') or {}).get('artifact', {}).get('path')
        if p and 'natives' not in p and os.path.exists(os.path.join('instance/libraries', p)):
            out.append(os.path.join('instance/libraries', p))
print(':'.join(dict.fromkeys(out)))
PY
)
L=instance/libraries
CP="$L/net/neoforged/neoforge/<ver>/neoforge-<ver>-client.jar:\
$L/net/neoforged/neoforge/<ver>/neoforge-<ver>-universal.jar:\
$L/net/minecraft/client/<mc>-<ts>/client-<mc>-<ts>-srg.jar:$CP"

# 2. compile + package
javac -proc:none -nowarn -cp "$CP" -d build/classes vonix/<modid>/*.java
jar --create --file <modid>.jar -C build/classes . -C . META-INF -C . pack.mcmeta
cp <modid>.jar instance/mods/
```

The json-derived classpath alone is **not** enough: `net.minecraft.client.*` lives in the
`neoforge-*-client.jar` and `net.neoforged.neoforge.client.event.*` in `neoforge-*-universal.jar`,
neither of which appears in the library list. Missing them fails as
`package net.minecraft.client does not exist`, which reads like a broken toolchain rather than a
missing jar. Verify before compiling by probing the jars directly:

```sh
for c in net/minecraft/client/Minecraft net/neoforged/neoforge/client/event/ClientTickEvent; do
  for j in $(echo "$CP" | tr ':' ' '); do
    unzip -l "$j" 2>/dev/null | grep -q "$c.class" && { echo "$c -> $(basename $j)"; break; }; done
done
```

Minimum viable mod: `META-INF/neoforge.mods.toml` (modLoader `javafml`, `loaderVersion "[4,)"`,
`modId`, one `[[dependencies.<modid>]]` for `neoforge`), a `pack.mcmeta`
(`{"pack":{"description":"...","pack_format":34}}`), and the class. The event hook form on
1.21.1 NeoForge is the annotation, not the older inner class:

```java
@Mod("<modid>")
@EventBusSubscriber(modid = "<modid>", bus = EventBusSubscriber.Bus.GAME, value = Dist.CLIENT)
public class GateProbe {
    @SubscribeEvent
    public static void onTick(ClientTickEvent.Post event) {
        var mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) return;
        if (mc.particleEngine == null) return;   // resources not ready yet
        ...
    }
}
```

Two operating rules:

- **Delete the probe jar from `instance/mods` the moment the session ends.** It is scaffolding; left
  in place it ships in the next packaged pack and pollutes a player-facing artifact. Keep the source
  and jar under a separate `probemod/` directory, never inside the candidate mod set.
- Reach private state by reflection (`getDeclaredField` + `setAccessible`) exactly as in the
  debugger path — the advantage here is that you may also *call* methods on live objects, which the
debugger cannot.

## Sampling discipline — a continuous stream must be windowed, and the phase verified

A probe that prints every N ticks produces a continuous timeline; the measurement is the timeline
**cut against the input schedule**. Two failures come from skipping this:

- **Label windows by wall clock, then slice.** Record `(phase, start, end)` as you drive input, and
  cut the sample stream by timestamp. Slicing by "last N samples" silently shifts when a phase runs
  long or a client stutters.
- **Verify the phase actually engaged before reading its window.** A dragon that is parked reports
  `y` constant and a frozen tick counter, so every derived value is legitimately zero and the window
  measures the idle state, not the action. Include a monotonic counter and a physical state in the
  probe output (`tickCount`, `y`, position) and assert they moved across the window. A whole run of
  `0.000` readings was one parked entity, not a broken field.
- **Discard the first ~1s of every input hold.** The leading samples carry interpolation, turbulence
  and settling from the previous state; steady-state holds are what the criterion is about.

## Reporting discipline

If the control passes but the measurement still yields no defensible curve, the criterion is **OPEN**.
Report the control, the values observed, the branch analysis, and the fact that the instrument could
not reach the quantity — do not pick the most favourable trial, and withdraw any earlier number that
came from the instrument since invalidated. A gate that closes with an explicit OPEN item is worth more
than one closed on an instrument you cannot defend.

Distinguish three verdicts, and never spend them interchangeably:

- **PASS** — the measured property is inside its band, on an instrument with a passed control.
- **OPEN** — the instrument could not reach the quantity. State the method that would, and whether it
  is worth a second session.
- **N/A** — the *stimulus* turned out not to exist, so the criterion has no subject. Discovering that
  steering input does not drive the quantity at all is a finding, not a pass: report it as N/A with the
  evidence (input held, value did not respond, A and D not separated) and say what the shipped
  behaviour actually is. Recording N/A as PASS converts an absence into a false capability claim, and
  quest text or docs written from it will promise a mechanic the mod does not have.

When a setting was flipped to isolate a measurement, the run that describes shipped behaviour must
re-read that setting from the live process (a config value printed by the probe), not from the file —
proof that the edit took effect, not just that it was written.
