# False controls: when a negative test passes for the wrong reason

A negative control (remove the fix → expect the failure to reappear) is only evidence if the run
actually consumed the state you think it did. Both failure shapes below are silent, and both make
a bug look absent when it was never removed.

## The mutation was regenerated

You delete the thing under test from a *derived* tree — `build/resources`, `dist/`, a copied
fixture — and a build step recreates it from source before the test runs. The control passes
because the fix was still there.

- Delete from the **source** the generator reads, not from generated output.
- Assert the absence immediately before the run with a fresh search over every tree the process
  could read: `find <src> <build> -name '<artifact>' | wc -l` → must be 0.
- Trust that count, not your memory of what you ran. A `mv` that reported success can be undone by
  the next build step.

If the control and the fix run produce the same result, suspect this before concluding the fix is
unnecessary — or that the bug never existed.

## The switch never reached the process

An env var, `-D` flag, or CLI argument set on the **launcher** does not necessarily reach the
**forked child** that does the work. Gradle run configurations, test runners and wrapper scripts
all fork. The probe doesn't run, produces no output, and that silence reads as "nothing wrong
found".

- For Gradle, a `-D` on `gradlew` is a property of the Gradle JVM. Forward it into the child with
  `jvmArgument "-Dflag=${project.property('flag')}"` and pass `-Pflag=true`.
- `--args` can also collide with a run config's own program arguments; check whether the config
  appends its own before fighting `--args`.
- Confirm the child observed the setting by grepping *its* output for a marker line that only
  prints when the setting is on. A flag you set is not a flag it saw.

## Make silence unambiguous

When a check is silent, silence is ambiguous between "passed" and "never ran". Give every probe
an explicit positive marker — `RESULT=PASS`, `RESULT=FAIL`, `GUARD=ABSENT`, `FLAG=on` — and grep
for it. Then "no marker" is a diagnosable third state (didn't run) instead of a false reassurance.

Log the marker once, not per iteration, so it survives log rotation and is easy to find.

## Before reporting

- Paired gates need the two runs to differ in exactly one variable — state which, and prove the
  control reached that state.
- Re-run the surviving gate on the artifact you will actually ship. A rebuild invalidates the
  previous run, even when the source is unchanged.
- A control you had to run three times to get right is still a valid control — but say which
  attempt was the real one, and never report the earlier contaminated passes as results.
