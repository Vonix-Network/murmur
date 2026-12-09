# Chunk-IO stall signature: watchdog kill with a region-file write stuck in the kernel

Use this when a modded Forge/Pterodactyl server repeatedly dies with `ServerHangWatchdog detected that a single server tick took 60.00 seconds`, `Suspected Mods: NONE`, and no mod frames anywhere in the blocking path.

## Signature to confirm (do not pattern-match on the header alone)

Server thread, innermost first:

```text
ServerChunkCache.getChunk(..., requireChunk=true) / getChunkBlocking
 -> ChunkMap.lambda$scheduleChunkLoad$16 -> ChunkMap.readChunk
 -> ChunkStorage.read -> IOWorker.load  (CompletableFuture.join, parked)
```

Then open the thread dump and find the IO worker:

```text
"IO-Worker-N" RUNNABLE (in native)
  sun.nio.ch.FileDispatcherImpl.pwrite0
  ... FileChannelImpl.write
  net.minecraft.world.level.chunk.storage.RegionFile.write(ChunkPos, ByteBuffer)   # or writeHeader()
  - locked <RegionFile@...>
```

Every other `IO-Worker-*` thread idle in `SynchronousQueue.poll`, no thread blocked on the RegionFile monitor.

## Reading it correctly

- The server thread is doing a **blocking chunk load** because the caller required an already-loaded chunk; that is normal on-demand loading, not a mod defect.
- `pwrite0` is a syscall. A thread parked there for >=60 s means the write did not come back from the kernel: storage stall on the host (contended node, IO throttling, network/overlay filesystem), not a Java lock or mod logic.
- Idle sibling workers plus a single stuck writer is the **head-of-line blocking** shape: queued chunk IO never starts while the queue/mailbox is occupied, so every subsequent chunk read parks too, and the main thread parks with it.
- Because the write holds the RegionFile monitor, any read of the same region file is also barred — but absence of a `waiting to lock <RegionFile>` thread is not counter-evidence if the read task had not started yet.

## Quantifying before reporting

Sample more than the owner-supplied files: read the header and thread dump of several reports from the same window and bucket them (this signature vs `StackOverflowError` vs anything else). Report the verified count out of the sampled count, not the folder total.

A `StackOverflowError` report is normally followed ~60 s later by one of these watchdog reports whose dump has **no** `Server thread` at all — the owner thread died with the exception and the watchdog then hard-stopped the process. That follow-on is a symptom of the first crash, not a second root cause.

## Mitigation ladder (each needs owner authority; none is a root fix)

1. Host storage check: node-level `iostat`/`dmesg` latency during the stall window (not visible from the panel API).
2. `sync-chunk-writes=false` in `server.properties` (restart): removes per-chunk fsync pressure; the common mitigation, trades power-loss durability.
3. `max-tick-time` (default `60000`, milliseconds): raise it to convert a transient stall from a crash into lag; `-1` disables the watchdog. Leaving it disabled hides a genuinely wedged server — prefer a bounded value and report the trade-off rather than silently disabling.
4. Reduce IO pressure: view/simulation distance, entity counts, per-chunk write volume.

Never present 2-4 as fixing the stall. State plainly that the stall mechanism needs host-level storage evidence to be proven.
