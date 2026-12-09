# Mixin build pipeline

Getting mixins to compile is easy; getting them to survive into a production jar is where
most time is lost. Applies to Forge/Fabric/NeoForge alike, with Forge 1.20.1 specifics noted.

## The failure that looks like a naming problem

```
error: Unable to locate obfuscation mapping for @Inject target get
```

This is not a wrong method name. The mixin annotation processor is running **without
obfuscation mappings**, so it cannot resolve the target to its SRG name. `compileOnly
'org.spongepowered:mixin:<ver>'` on its own produces exactly this. Confirm the method really
exists in the mapped jar before renaming anything:

```bash
javap -p -classpath "$HOME/.gradle/caches/forge_gradle/minecraft_user_repo/net/minecraftforge/forge/<mcver>-<forgever>_mapped_official_<mcver>/forge-<mcver>-<forgever>_mapped_official_<mcver>.jar" \
  net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager
```

## The failure that looks like success

Plugin-only wiring (MixinGradle `0.7.x`, `mixin { add sourceSets.main, 'mixins.<id>.refmap.json' }`)
compiles and produces a jar **with no refmap inside it**. Dev runs use mojmap names so the
mixin applies; production runs use SRG names, so the same jar fails or silently does nothing.

The working combination is plugin *and* processor:

```groovy
// settings.gradle -> pluginManagement.repositories
maven { url = 'https://repo.spongepowered.org/repository/maven-public/' }

// build.gradle
plugins {
    id 'net.minecraftforge.gradle' version '[6.0,6.2)'
    id 'org.spongepowered.mixin' version '0.7.+'
}
mixin {
    add sourceSets.main, "mixins.<id>.refmap.json"
    config "mixins.<id>.json"
}
dependencies {
    annotationProcessor 'org.spongepowered:mixin:0.8.5:processor'   // generates the refmap
}
jar { manifest { attributes(["MixinConfigs": "mixins.<id>.json"]) } }
```

## Gate: prove the refmap is in the artifact

```bash
unzip -l build/libs/<mod>.jar | grep -i refmap
unzip -p build/libs/<mod>.jar mixins.<id>.refmap.json
```

The refmap must map the source name to an SRG name **with descriptor**, e.g.
`"get": "Lnet/minecraft/.../StructureTemplateManager;m_230407_(Lnet/minecraft/resources/ResourceLocation;)Ljava/util/Optional;"`.
A missing refmap passes `gradlew build` and every dev test; treat its absence as a build failure.

## Mixin config and metadata

```json
{ "required": true, "minVersion": "0.8.5", "package": "<pkg>.mixin",
  "compatibilityLevel": "JAVA_17", "refmap": "mixins.<id>.refmap.json",
  "mixins": ["TargetMixin"], "injectors": { "defaultRequire": 1 } }
```

`defaultRequire: 1` makes a missing target fail loudly instead of silently no-op'ing — what you
want for a deliberate patch, and the reason not to ship without a boot test.

Write `mods.toml` with literal values when editing by hand. The MDK template's
`${mod_id}`-style placeholders are not valid TOML for editors, validators, or the file tools,
and they obscure what actually ships. Server-only mods need `displayTest="IGNORE_SERVER_VERSION"`
so vanilla clients can still join; the default `MATCH_VERSION` blocks them.

## Boot gate before anyone else runs it

```bash
mkdir -p run && echo "eula=true" > run/eula.txt
JAVA_HOME=<jdk-17> ./gradlew runServer --no-daemon > runserver.log 2>&1
```

Grep for three things, not one:

- the mod's own startup line (proves the class loaded and config registered),
- `Mixing <MixinClass> from <config>.json into <target>` (proves the injector bound),
- `Done (` (proves the whole mod stack reached a running server).

In a dev run `Reference map 'mixins.<id>.refmap.json' ... could not be read` is expected and
benign; production is the case that needs the refmap. A `gradlew build` exit code of 0 without
these three lines is not acceptance.

## Java toolchain

Forge 1.20.1 targets Java 17 even when the runtime server runs Java 21. Export `JAVA_HOME` and
`PATH` for `gradlew` (on Windows the JDKs under `~/.jdks/jdk-17*` are already present); a `java:
command not found` in a git-bash shell means `PATH`, not a missing install.
