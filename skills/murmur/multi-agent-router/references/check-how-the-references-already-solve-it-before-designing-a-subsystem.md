<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Check how the references already solve it before designing a subsystem

When the owner asks to build a subsystem that mature agents already have (a plugin system,
a compaction chain, a session tree, a capability registry), read their actual source **before**
writing the design. Designing from first principles produced a plugin system that could only
*report* on plugins, while both references load and run them: omp has one `defineCapability`
registry covering 18 extension points, Hermes has `register(ctx)` with typed registrars. The
work was not wrong, it was answering a smaller question than the owner asked.

```bash
# omp: one abstraction, many extension points
ls <omp>/packages/coding-agent/src/capability/        # tool, skill, hook, mcp, prompt, …
grep -n 'export type HookEvent' -A 20 <omp>/…/extensibility/hooks/types.ts
# hermes: manifest-declared hooks + typed registration
grep -rn 'def register_' --include='*.py' <hermes>/agent/ <hermes>/plugins/ | grep -oE 'def register_[a-z_]+' | sort -u
```

Two rules that survive contact with both:

- **An extension point you do not execute is not an extension point.** A manifest that declares
  `hooks:` while nothing dispatches them is documentation. Ship the dispatcher in the same
  change, or state plainly that the surface is read-only.
- **Bound every hook before enabling it.** A hook that hangs must not hold a turn; a hook that
  fails must not stop the next one; a hook path must not escape its plugin's own root. Each of
  those is a test, not a comment — the versions that matter spawn a real subprocess and assert
  on its behaviour, so a struct-only test cannot pass while the dispatcher is broken.

Match the extension mechanism to the runtime, not to the reference. omp loads TypeScript and
Hermes imports Python because both are interpreters; a single static binary loading native
plugin code would need a dynamic-library ABI and let a plugin panic take the agent down. An
external command fed JSON on stdin gets the same practical power with no new unsafe surface —
and the cost (a process per hook per event) is why hooks must be opt-in per event and
time-bounded.
