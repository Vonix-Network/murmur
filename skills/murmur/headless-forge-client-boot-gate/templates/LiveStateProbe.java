// Live-state probe template — copy, change the target, never ship.
//
// Scaffolding mod: own mod id, CLIENT dist only, kept out of the release repo.
// Proves runtime state AFTER the resource reload, which a boot gate cannot.
//
// Replace: MODID, and the two probe classes. Keep the marker/exit pattern.

package com.example.thingverity;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.minecraft.client.Minecraft;

import java.lang.reflect.Field;
import java.util.concurrent.CompletableFuture;

@Mod(value = LiveStateProbe.MODID, dist = Dist.CLIENT)
public class LiveStateProbe {

    public static final String MODID = "thingverity";
    private static boolean done = false;

    @SubscribeEvent
    public static void onClientTick(ClientTickEvent.Post event) {
        if (done) return;

        Minecraft mc = Minecraft.getInstance();
        // Registries and resource-bound state are not ready before this.
        if (mc.particleEngine == null || mc.level == null) return;

        done = true;
        try {
            probe();
        } catch (Throwable t) {
            marker("EXCEPTION", t.toString());
        } finally {
            marker("END", "ok");
            // Deterministic exit — never wait on a GUI that cannot close itself.
            CompletableFuture.runAsync(() -> Runtime.getRuntime().halt(0));
        }
    }

    private static void probe() throws Exception {
        // --- SUSPECT -------------------------------------------------------
        // Read the real object. NEVER re-implement the class under test: a
        // hand-rolled mock can be wrong in exactly the way you are detecting.
        Object suspect = reflectField(
                Class.forName("com.example.target.SomeRegistry"),
                null, "spriteMap");
        marker("SUSPECT_PRESENT", String.valueOf(suspect != null));

        // --- CONTROL -------------------------------------------------------
        // Always probe an unaffected sibling. One broken value proves nothing;
        // the same measurement healthy on a sibling identifies the variable.
        Object control = reflectField(
                Class.forName("com.example.target.SomeRegistry"),
                null, "unaffectedSpriteMap");
        marker("CONTROL_PRESENT", String.valueOf(control != null));
    }

    private static Object reflectField(Class<?> type, Object instance, String name)
            throws ReflectiveOperationException {
        Field f = type.getDeclaredField(name);
        f.setAccessible(true);
        return f.get(instance);
    }

    private static void marker(String key, String value) {
        System.out.println("PROBE_RESULT " + key + "=" + value);
    }
}
