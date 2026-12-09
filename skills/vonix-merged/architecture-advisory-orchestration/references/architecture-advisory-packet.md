# Architecture-advisory packet and Sol review template

Use this as a reusable structure for a read-only architecture recommendation. Replace placeholders; do not copy secrets or raw protected payloads.

## Packet fields

```yaml
candidate_id: <unique immutable id>
risk: <R0-R4 and reason>
data_class: <public | sanitized | protected metadata>
hermes:
  version: <observed version>
  model: <observed model id>
  provider: <observed provider alias>
  memory_status: <observed active provider state>
  prompt_size_snapshot: <path or bounded values>
sources:
  - name: <component>
    repository: <url>
    revision: <commit/tag/digest>
proposed_roles:
  authority: <native Hermes/project profiles>
  primary_external_candidate: <one component or none>
  optional_reference: <bounded/on-demand component>
  deferred: [<components>]
seed:
  include: [<curated source-backed records>]
  exclude: [<secrets, raw transcripts, caches, etc.>]
forbidden_effects: [install, config edit, restart, publish, message, credential change]
benchmarks: [<fixed representative tasks and pass thresholds>]
rollback: <native-only recovery path>
```

Freeze the packet before sending it to the reviewer. If any material source, role, scope, or authority changes, create a successor candidate and rerun review.

## Exact Sol route shape

First run a bounded non-sensitive route probe through the real Codex client:

```text
codex exec \
  -m openai/gpt-5.6-sol \
  -s read-only \
  --skip-git-repo-check \
  --ephemeral \
  --color never \
  -C /isolated/non-repository-dir \
  -o /evidence/route-probe-output.txt \
  - < /evidence/route-probe.md
```

Start without a provider override. Read the transcript header for the actual model and provider, and verify complete output, exit status, sandbox, working directory, and durable output. A model string in the prompt is not route proof.

Then run the substantive advisory using the same read-only boundary and a distinct output file. Require JSON only with fixed keys:

```text
verdict
primary_authority
primary_external_candidate
roles
preseed
stages
blockers
risks
required_benchmarks
owner_actions
mutations_made
scope_coverage
```

The parent must independently parse and read back the durable output. Require `mutations_made: false`; reject missing, partial, malformed, candidate-mismatched, or prose-only output as no verdict. A `CONDITIONAL` report is an advisory with open gates, never installation approval.

## Combined-memory role matrix

| Layer | Initial role | Initial write/injection mode | Promotion gate |
|---|---|---|---|
| Hermes native + project profiles | authority and hot memory | existing/native | remains available and recoverable |
| External project-memory candidate | one primary retrieval candidate | isolated, read-only canary | provenance, version scope, isolation, stale handling, benchmark, rollback |
| Repository/document reference | cold reference | explicit on-demand, bounded | adds measurable coverage without duplication or prompt growth |
| User/customer memory | deferred preference layer | disabled or synthetic-only canary | proven need, consent/retention, namespace and deletion controls |
| Skill-selection optimizer | routing experiment | shadow/audit only | mandatory-skill recall and bypass tests |

Do not activate multiple automatic writers/injectors at once.

## Seed and adversarial checks

Seed project/version-scoped source-backed records, hashes, verification dates, supersession links, accepted/rejected decisions, and authoritative references. Add deliberately stale, conflicting, similarly named, absent-evidence, and prompt-injected records to the test corpus.

Exclude credentials, `.env` values, tokens, keys, cookies, raw protected payloads, unbounded private/Discord transcripts, build caches, generated binaries, full host trees, and facts without source lineage.

## Parent validation checklist

- [ ] packet candidate ID and source revisions are fixed;
- [ ] live Hermes status is observed rather than inferred from installed files;
- [ ] route probe header matches the requested Sol model and reports the actual provider;
- [ ] read-only sandbox and isolated working directory are proven;
- [ ] substantive output is complete JSON and parses independently;
- [ ] `mutations_made` is false;
- [ ] authority and primary retrieval candidate are reported separately;
- [ ] blockers include compatibility, licensing/dependencies, storage, namespace isolation, stale precedence, prompt injection, and rollback where unproven;
- [ ] no effect is performed or implied;
- [ ] owner actions are separate from advisory disposition;
- [ ] packet/report hashes and evidence paths are recorded.
