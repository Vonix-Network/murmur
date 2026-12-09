# Worker server lifecycle closure

Use this reference when a Grok coding worker may start a dev server, preview server, watcher, browser host, or other long-lived process.

## Safe pattern

1. Keep the worker's required deliverable a durable result artifact, not a running server.
2. If the worker needs a server for inspection, require a bounded/background process with a known candidate-owned port and a recorded PID or process handle.
3. Run health and HTTP checks outside the worker when practical. Parent-owned checks should target the exact built candidate, not an assumed source state.
4. Ensure the worker can finish and write its structured result while the server is running; do not leave a foreground server as the final command in a bounded worker session.
5. After checks, terminate only candidate-owned processes and verify the port is closed. Preserve the process output as evidence if it contains a useful failure or lifecycle fact.

## Recovery

If the worker appears hung or the result artifact is missing:

- inspect the worker log, process state, child process tree, and candidate-owned listening ports;
- distinguish an active long-lived server from a model/tool loop or incomplete implementation;
- recover or resume the same lineage only after the durable result and source state are reconciled;
- do not call a zero exit, open port, or HTTP 200 completion evidence;
- do not kill unrelated services or use a broad process pattern;
- after any parent repair, issue a successor pin and rerun all candidate-bound gates and independent review.

## Reporting

Record the server command, candidate path, port, health result, cleanup result, and any residual browser/runtime limitation. A local preview is inspection evidence only; it is not publication or production authority.
