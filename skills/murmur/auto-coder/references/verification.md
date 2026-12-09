<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Verification

Validate a saved workflow brief through the `terminal` tool:

```text
python3 -c "from pathlib import Path; import re; p=Path('<brief-file>'); t=p.read_text(); required=['Mission:','Ticket/pin:','Route/mechanism:','Role:','Own:','Do not touch:','Requirements:','Steps:','Budget:','Output:','Failure:','Authority:']; assert all(x in t for x in required); assert not re.search(r'you are (GPT|Opus|Sol|Luna|Terra|model)',t,re.I); print('PASS workflow brief')"
```

The brief passes only if its contract is complete and model identity is supplied by the launcher. The actual code task still requires candidate-pinned tests, independent verification when triggered, and separate owner effect authority.
