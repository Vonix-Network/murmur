# Console readback driver: contract, traps, and evidence

Use with `scripts/console-readback-driver.py` for the two-phase persistence gate
described in `references/persistence-readback-and-network-isolation.md`. This file
is the "why" behind the driver's choices and the checklist for reading its output —
follow it rather than editing the script per test.

## Contract

- Invoke one phase per process, **inside** the egress-isolated namespace, so the
  server JVM inherits it. The script proves isolation itself and exits `3` without
  launching if outbound is reachable.
- It refuses to start when the pack root has no `world/`: a driver that will boot a
  fresh world silently converts a persistence test into a boot test.
- Phase 1 = write markers, pre-stop reads, remove tickets, unpause, flush, stop.
  Phase 2 = restart the same world, re-add tickets, re-read, compare, stop.
- Evidence lands per phase: `boot<N>.stdout.log`, `boot<N>.events.jsonl`,
  `boot<N>.summary.txt`. Hash all three; the log is the authoritative record.

## The three traps the driver exists to close

1. **The response matcher must be the response logger.** Accepting any recent game
   line as a command's reply lets an asynchronous warning be scored as the answer.
   The lag warning (`Can't keep up! Is the server overloaded?`) is emitted by
   `MinecraftServer` and lands exactly between dispatch and reply on a loaded boot,
   so the step is judged against unrelated text and reports a *false failure* —
   the opposite of the usual silent-skip failure and harder to spot, because a red
   result normally reads as a real defect. Accept only the command-response logger
   and skip the warning class by text; on no match, time out rather than returning
   whatever arrived.
2. **A driver flag that disagrees with fresh console text is wrong.** Forge 1.18.2
   prints `Modified block data of …` for a `data merge block`; a driver waiting for
   a "block entity data" phrasing never matches, marks the step failed while the
   server accepted it, and — worse — leaves the later pre-stop read unissued, so the
   whole comparison degrades to "commanded payload vs reopened payload". Score from
   the raw server lines.
3. **`setblock … chest replace` fails on an identical chest** (`Could not set the
   block`). Place `minecraft:air` first, then the chest; otherwise the item step is
   skipped for a reason that looks like a command problem.

## Reading the evidence

- **The pre-stop read must exist and must come before any ticket removal.** Without
   it the test still "passes" while proving only that the payload you typed is the
   payload you later read — a tautology. Treat a missing pre-stop read as an
   incomplete gate, not a pass.
- **Distinguish unloaded-position evidence from a logged unload.**
  `That position is not loaded` shows the position is not resident; it is not an
  `Unloading chunk` log line. Claim only what you have.
- **A field the driver records is not necessarily a field it asserts.** If a poll
   line, a ticket result, or an exit value is written to the summary but never
   compared, say so — the summary blocks a reviewer from calling it verified, and
   the check should be promoted into the script rather than trusted by eye.
- **Two boots must be provably two processes.** Compare the per-boot netns, the
   driver pid, and the `level.dat` hash chain
   (`boot1.pre != boot1.post == boot2.pre != boot2.post` is the shape that shows a
   save at each teardown). A same-world second boot with identical netns evidence
   proves nothing about a restart.
- **The summary is a convenience; the raw log wins.** On disagreement, re-read the
   stdout log before recording any step.

## Do not extend this driver into a failure-path claim

A healthy marker round-trip exercises the no-failure path only. Forced storage
failure, player-GUI container paths, and third-party causality each need their own
gate; record them `UNRUN`. A green two-phase run must never be reported as proof
that the save-failure path behaves.
