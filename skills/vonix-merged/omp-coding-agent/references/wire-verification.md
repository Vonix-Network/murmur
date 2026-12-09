# Proving a gateway wire before declaring it

A gateway that answers on one wire does not necessarily serve another. These are the raw
probes to run **before** writing a provider block, so a wrong assumption fails here rather
than as a confusing runtime error later.

Read the key out of the profile config into a shell variable and keep it off the command
line where possible. Never echo it.

## 1. What does the gateway actually serve?

```sh
curl -s https://HOST/v1/models -H "Authorization: Bearer $KEY" \
  | python3 -c 'import sys,json; d=json.load(sys.stdin); \
      ids=sorted(m["id"] for m in d.get("data") or []); print(len(ids)); print("\n".join(ids))'
```

Do this first. A gateway may serve far fewer models than assumed (two, in one case), and
seeding ids it does not have fails at request time, not at load time. For an aggregate
gateway, note whether ids carry an `org/` prefix — that prefix is part of the id.

## 2. Does the Responses wire exist?

```sh
curl -s -o /tmp/r.json -w '%{http_code}\n' -X POST https://HOST/v1/responses \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"MODEL_ID","input":"say OK"}'
```

The status alone is not enough — confirm the payload is a real Responses object:

```sh
python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d.get("object"))'
# expect: response
```

A 200 carrying an error envelope, or an `object` that is not `response`, means the route is
proxied to something else. Do not declare `openai-responses` on it.

## 3. Does the Messages wire exist?

Anthropic-shaped auth differs: `x-api-key`, not a bearer token, plus a version header.
`max_tokens` is mandatory rather than defaulted.

```sh
curl -s -o /tmp/m.json -w '%{http_code}\n' -X POST https://HOST/v1/messages \
  -H "x-api-key: $KEY" -H 'anthropic-version: 2023-06-01' \
  -H 'content-type: application/json' \
  -d '{"model":"claude-haiku-5-5","max_tokens":32,
       "messages":[{"role":"user","content":"say OK"}]}'

python3 -c 'import json; d=json.load(open("/tmp/m.json")); \
  print(d.get("model"), (d.get("content") or [{}])[0].get("text"))'
```

## 4. Chat completions, and which reasoning field it uses

```sh
curl -s -X POST https://HOST/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"MODEL_ID","messages":[{"role":"user","content":"say OK"}]}' \
  | python3 -c 'import sys,json; m=json.load(sys.stdin)["choices"][0]["message"]; \
      print("keys:", sorted(m)); print("text:", m.get("content"))'
```

Inspect the message keys: `reasoning_content` and `reasoning` both indicate the gateway
emits thinking, and the presence of either means the model entry wants
`reasoning: true`. Absence of both means there is nothing to declare.

## 5. Then the only gate that matters — tools, per wire

A chat-only probe passes straight through broken tool-call encoding. From a scratch
directory, per declared route:

```sh
echo wire-ok > probe.txt
omp -p --no-session --mode json --cwd "$PWD" --model '<provider>/<model>' \
  'read probe.txt and reply with its contents only' 2>&1 | tail -1
# expect: wire-ok
```

Run it for **each wire**, not once for the config. Responses and Messages are separate
code paths on the gateway side, so one wire passing says nothing about the others.

## After probing: restore the role defaults

Probe runs can rewrite `modelRoles.default` in `~/.omp/agent/config.yml`. Re-read the file
after the probe sweep and restore the intended defaults, then confirm with a no-flag run:

```sh
omp -p --no-session --mode json 'hi' \
  | grep -o '"provider":"[^"]*","model":"[^"]*"' | head -1
```

The reported provider/model is the contract; the file's contents are only a claim.

## Credential hygiene while probing

If you stage a key to a temp file to build the prompts, delete the temp copies when done
and verify the config files contain zero literal keys:

```sh
grep -cE 'apiKey: [A-Za-z0-9]{20}' ~/.omp/agent/models.yml ~/.omp/agent/config.yml
ls -la ~/.omp/.env   # expect -rw-------
```
