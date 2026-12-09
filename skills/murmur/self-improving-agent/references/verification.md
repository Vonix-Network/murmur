<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Verification

Run a source- and contract-level check through the `terminal` tool:

```text
python3 -c "from pathlib import Path; import re,yaml; p=Path('<workflow-file>'); t=p.read_text(); m=re.match(r'^---\\n(.*?)\\n---\\n',t,re.S); assert m; f=yaml.safe_load(m.group(1)); required=['maintenance contract','Isolation','durable','RLS','meter','scrub','lease','rollback','Verification']; assert all(x.lower() in t.lower() for x in required); assert f['author']=='Hermes' and len(f['description'])<=60 and f['description'].endswith('.'); assert 'BLOCKED:effector' in t; print('PASS self-maintaining SaaS contract')"
```

The check proves only that the workflow artifact contains the required contract. Production acceptance additionally requires candidate-pinned gates, fresh route evidence, real tenant/user-path tests, verified backup/restore, mapped SLO/security/supply-chain/money-path controls, independent review, and separate owner effect authority.
