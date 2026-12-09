# Agent Zero embedding route recovery

## What failed

A live Agent Zero preset used:

```yaml
embedding:
  provider: huggingface
  name: meta-llama/Llama-2-70b
  api_base: ''
```

Agent Zero's model factory only selected its local SentenceTransformer wrapper for `provider: huggingface` when the model name started with `sentence-transformers/`. Because this name did not match that branch, the request fell through to the LiteLLM embedding wrapper. The memory plugin then called `embed_query("example")` while initializing the FAISS index, and the OpenAI-compatible upstream returned `404 route_not_found`.

This produced a repeatable startup/monologue failure rather than a chat-model failure.

## Safe repair pattern

1. Discover the actual Agent Zero container/process and persistence mount. Do not assume the host path or container name.
2. Read the selected preset pointer and the global `presets.yaml`. Confirm the active preset and inspect the embedding slot independently from chat/utility slots.
3. Inspect the live Agent Zero model factory when provider behavior is uncertain. Confirm whether the intended provider/name pair selects a local or LiteLLM wrapper.
4. Freeze a credential-free candidate that changes only the embedding slot. For local Hugging Face embeddings, use a real SentenceTransformer model, for example:

   ```yaml
   embedding:
     provider: huggingface
     name: sentence-transformers/all-MiniLM-L6-v2
     api_base: ''
   ```

5. Validate the candidate with Agent Zero's `parse_preset_collection`, hash it, and record the live target, prior hash, backup path, and allowed effect.
6. Re-check the live target hash before writing. Preserve the old file as a rollback backup, then apply the candidate atomically.
7. Restart Agent Zero only when needed to reload the changed model configuration; treat the restart as a separate bounded service effect.
8. Run fresh verification against the exact live file: parser, effective embedding provider/name, and a real local `embed_query("example")` probe when the model is available locally. Record the resulting vector length. A UI redirect or service-active state is not enough.

## Remote endpoint branch

If a remote embedding model is required, keep it separate from the chat/Responses route. The configured base must resolve to an endpoint that implements:

```text
POST <api_base>/embeddings
```

where `<api_base>` is normally the API root such as `https://host/v1`, not `/chat/completions` or `/responses`. Test from the same Agent Zero runtime with a secret-safe request and do not print the key. A chat-only or Responses-only gateway cannot satisfy the embedding slot.

## Verification evidence from the recovered case

- Candidate changed exactly one field: `embedding.name`.
- Agent Zero parser accepted the candidate.
- The live hash matched the candidate hash after the write.
- The effective embedding configuration resolved to `huggingface` plus `sentence-transformers/all-MiniLM-L6-v2`.
- The actual local embedding probe passed with vector length `384`.
- The container was restarted and the local HTTP root returned `302`.
- The pre-change file was retained as a timestamped backup.

Do not treat this specific model name or vector length as universal. Re-run the local probe for the exact selected model.
