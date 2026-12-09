<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Probe the exact model id against the provider's live catalog before dispatch

A model name that a provider does not serve fails in seconds with `HTTP 400: Invalid Model
Name`, and the worker writes nothing — easy to miss among slow lanes. A configured provider
`default_model`, an earlier run's model string, and a name that looks canonical are all
untrusted. Enumerate `GET <provider>/models` and require the exact id to appear before
spending a dispatch; a family/API-mode check alone does not establish the id exists.

```bash
python3 - <<'PY'
import yaml, urllib.request, json
c = yaml.safe_load(open('/path/to/config.yaml'))
p = c['providers']['<provider>']
req = urllib.request.Request(p['api'].rstrip('/')+'/models',
                             headers={'Authorization': 'Bearer '+p['api_key']})
ids = [m['id'] for m in json.load(urllib.request.urlopen(req, timeout=20))['data']]
print('MATCH' if '<exact-model-id>' in ids else 'MISSING', [i for i in ids if 'prefix' in i])
PY
```

Do this once per provider per wave, keep the printed id list, and dispatch only ids you
saw. Two further reasons the check earns its cost: providers serve the same family under
different ids (a bare model name on one, a vendor-prefixed id on another), and a chat-shaped
endpoint does not necessarily expose Anthropic- or Responses-shaped routes — a client that
hardcodes a path suffix will 404 against it no matter how correct the model id is. Probe the
route shape as well when an external CLI must speak to a non-native provider.
