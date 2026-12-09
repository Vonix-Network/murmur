<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Probe the exact model id before a wave

A provider key is not a model id, and the same family is spelled differently per gateway.
A wrong spelling returns `HTTP 400: Invalid Model Name` and the worker dies in seconds —
easy to miss among slow lanes.

```python
import re, json, urllib.request
cfg = open('/home/vibegonex/.hermes/profiles/<p>/config.yaml').read()
m = re.search(r'<provider>:\s*\n\s*api:\s*(\S+)\s*\n\s*api_key:\s*(\S+)', cfg)
base, key = m.group(1), m.group(2).strip('"\'')
req = urllib.request.Request(base.rstrip('/') + '/models',
                             headers={'Authorization': 'Bearer ' + key})
ids = [x['id'] for x in json.load(urllib.request.urlopen(req, timeout=25))['data']]
print('MATCH' if '<exact-model-id>' in ids else 'MISSING', [i for i in ids if 'prefix' in i])
```

Then a probe that must **execute a tool**, not answer from memory:

```python
delegate_task(tasks=[{'goal': 'Run `git -C <repo> rev-parse --short HEAD` and report the hash '
                              'and your model name.',
                      'context': 'Two actions only. Do not explore. Do not build.'}])
```

Read the transcript for a real `tool` line with a result plus `exit_reason=completed`.
