#!/usr/bin/env python3
"""A local Whisper server that speaks the OpenAI audio API.

A voice UI's `hosted` engine posts multipart audio here and expects
`{"text": ...}` back, exactly like OpenAI's `/v1/audio/transcriptions`. Running
one of these beside the app means a single model serves every user of the
deployment, and voice input works without a third-party key.

    python3 whisper-server.py --port 9000 --model tiny.en
    curl -s localhost:9000/health
    curl -s -F "file=@speech.webm" -F "model=whisper-1" \
        http://127.0.0.1:9000/v1/audio/transcriptions

Deliberately dependency-light: stdlib HTTP plus `faster_whisper`. No Flask, no
uvicorn — an operator should not have to assemble a web stack to get a mic
working.

Notes that cost time if rediscovered:
  * The model loads in a background thread so the port answers `/health` with
    `ready: false` while it warms. A blocking load makes the port look dead
    during a 20 s download, and the natural conclusion is a broken process.
  * `int8` on CPU is the smallest footprint that still transcribes speech.
  * `tiny.en` halts occasionally (a dropped plural, "round" for "brown"). That
    is the model, not the plumbing — judge the path by non-empty text, not by
    a perfect transcript.
  * `log_message(self, format, *args)` must use the base class's parameter
    names; naming the first one `fmt` is a signature mismatch.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def parse_multipart(body: bytes, content_type: str) -> dict[str, bytes]:
    """Split a multipart/form-data body into {name: bytes}.

    Enough for the shape a console sends (`file`, plus `model` and `language`);
    not a general parser. Fields are found by their `name` parameter and every
    other part is ignored.
    """
    marker = "boundary="
    index = content_type.find(marker)
    if index < 0:
        return {}
    boundary = content_type[index + len(marker):].strip().strip('"')
    if not boundary:
        return {}
    delimiter = b"--" + boundary.encode()
    out: dict[str, bytes] = {}
    for part in body.split(delimiter):
        if not part or part in (b"--\r\n", b"--"):
            continue
        split = part.find(b"\r\n\r\n")
        if split < 0:
            continue
        headers = part[:split].decode("utf-8", "replace")
        payload = part[split + 4:]
        if payload.endswith(b"\r\n"):
            payload = payload[:-2]
        name = None
        for line in headers.split("\r\n"):
            if "name=" in line.lower():
                after = line.split("name=", 1)[1]
                name = after.split(";")[0].strip().strip('"')
                break
        if name:
            out[name] = payload
    return out


class State:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self.model = None
        self.lock = threading.Lock()
        self.requests = 0

    def load(self) -> None:
        from faster_whisper import WhisperModel

        self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8")

    def transcribe(self, audio: bytes, language: str | None) -> str:
        with self.lock:
            assert self.model is not None
            handle, path = tempfile.mkstemp(suffix=".audio")
            try:
                with os.fdopen(handle, "wb") as stream:
                    stream.write(audio)
                segments, _info = self.model.transcribe(
                    path, language=language, vad_filter=True
                )
                return " ".join(segment.text.strip() for segment in segments).strip()
            finally:
                try:
                    os.unlink(path)
                except OSError:
                    pass


def make_handler(state: State):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):  # noqa: A002 - base class signature
            sys.stderr.write("[whisper] " + (format % args) + "\n")

        def _json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802 - base class signature
            if self.path.startswith("/health"):
                self._json(
                    200,
                    {
                        "ready": state.model is not None,
                        "model": state.model_name,
                        "requests": state.requests,
                    },
                )
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self):  # noqa: N802 - base class signature
            if not self.path.startswith("/v1/audio/transcriptions"):
                self._json(404, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0:
                self._json(400, {"error": "empty body"})
                return
            body = self.rfile.read(length)
            fields = parse_multipart(body, self.headers.get("Content-Type", ""))
            audio = fields.get("file")
            if not audio:
                self._json(400, {"error": "no file field"})
                return
            language = None
            if b"language" in fields:
                language = fields["language"].decode("utf-8", "replace").strip() or None
            started = time.time()
            try:
                text = state.transcribe(audio, language)
            except Exception as error:  # noqa: BLE001 - report, never crash the server
                self._json(500, {"error": f"transcription failed: {error}"})
                return
            state.requests += 1
            self.log_message(
                "transcribed %d bytes in %.1fs", len(audio), time.time() - started
            )
            self._json(200, {"text": text})

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--model", default="tiny.en")
    args = parser.parse_args()

    state = State(args.model)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    sys.stderr.write(
        f"[whisper] loading {args.model} on {args.host}:{args.port}"
        "/v1/audio/transcriptions\n"
    )
    sys.stderr.flush()
    threading.Thread(target=state.load, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("[whisper] stopping\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
