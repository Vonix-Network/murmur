import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * Bootstrap server.jar for a generic-Java Pterodactyl egg.
 *
 * The egg renders `java <flags> -jar server.jar`, but a Forge 1.17+ archive pack
 * has no runnable root jar. This class re-executes the pack's own launcher
 * contract with inherited stdio so the panel console, the `stop` command, and the
 * `Done (` readiness line all still reach the panel.
 *
 * Build (compile with the Java major the pack targets, 17 for 1.18-1.20.1 Forge):
 *   javac -d classes HermesForgeLauncher.java
 *   jar --create --file server.jar --main-class HermesForgeLauncher \
 *       -C classes HermesForgeLauncher.class
 *   java -jar server.jar nogui   # expect: [hermes-launcher] exec: ... then ModLauncher running
 *
 * The unix_args.txt path is discovered at runtime so the same jar survives a
 * Forge version bump; MC/loader identity comes from the pack, not this file.
 */
public final class HermesForgeLauncher {
    private HermesForgeLauncher() {}

    private static Path findUnixArgs(Path root) throws IOException {
        Path forgeRoot = root.resolve("libraries/net/minecraftforge/forge");
        if (!Files.isDirectory(forgeRoot)) {
            return null;
        }
        try (DirectoryStream<Path> versions = Files.newDirectoryStream(forgeRoot)) {
            for (Path version : versions) {
                Path candidate = version.resolve("unix_args.txt");
                if (Files.isRegularFile(candidate)) {
                    return candidate;
                }
            }
        }
        return null;
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        Path root = Path.of("").toAbsolutePath();
        Path unixArgs = findUnixArgs(root);
        if (unixArgs == null) {
            System.err.println("[hermes-launcher] FATAL: no libraries/net/minecraftforge/forge/*/unix_args.txt under " + root);
            System.exit(1);
        }
        List<String> command = new ArrayList<>();
        command.add(Path.of(System.getProperty("java.home"), "bin", "java").toString());
        if (Files.isRegularFile(root.resolve("user_jvm_args.txt"))) {
            command.add("@user_jvm_args.txt");
        }
        command.add("@" + root.relativize(unixArgs));
        command.add("nogui");
        for (String arg : args) {
            command.add(arg);
        }
        System.out.println("[hermes-launcher] exec: " + String.join(" ", command));
        Process child = new ProcessBuilder(command).inheritIO().start();
        Thread hook = new Thread(() -> {
            if (child.isAlive()) {
                child.destroy();
                try {
                    child.waitFor();
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                }
            }
        }, "hermes-shutdown");
        Runtime.getRuntime().addShutdownHook(hook);
        int exit = child.waitFor();
        try {
            Runtime.getRuntime().removeShutdownHook(hook);
        } catch (IllegalStateException ignored) {
            // already shutting down
        }
        System.exit(exit);
    }
}
