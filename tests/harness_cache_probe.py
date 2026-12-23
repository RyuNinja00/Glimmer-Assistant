"""Measure reported prompt reuse on identical local requests without saving generated text.

Run with Unsloth Studio Python and a loaded model. This checks usage reporting,
not answer quality. The short output limit deliberately bounds generation.
"""
from pathlib import Path
import json
import sys
import time

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "work"))
import local_studio as local


def usage(http, body):
    with http.post(local.base + "/v1/chat/completions", json=body, stream=body["stream"],
                   headers={"Authorization": "Bearer " + local.key}, allow_redirects=False,
                   timeout=90) as reply:
        if reply.status_code != 200:
            raise RuntimeError(f"Local completion returned HTTP {reply.status_code}")
        if not body["stream"]:
            return reply.json()["usage"]
        counters = None
        for line in reply.iter_lines():
            if line.startswith(b"data:") and line[5:].strip() != b"[DONE]":
                counters = json.loads(line[5:]).get("usage") or counters
        if not counters:
            raise RuntimeError("No streamed usage counters")
        return counters


def main():
    if local.base != "http://127.0.0.1:8888":
        raise SystemExit("Use the local Unsloth Studio instance on port 8888")
    model = local.status()["active_model"]
    if not model:
        raise SystemExit("Load a model in Unsloth Studio first")
    prefix = "\n".join(f"Line {n}. Pine cone, amber leaf, redwood." for n in range(240))
    with requests.Session() as http:
        http.trust_env = False
        for stream in (False, True):
            body = dict(model=model, messages=[dict(role="user", content=prefix + "\nReply with OK.")],
                        stream=stream, temperature=0.15, reasoning_effort="medium",
                        enable_tools=False, max_tokens=16)
            if stream:
                body.update(thread_id=f"cache-test-{time.time_ns()}", stream_options=dict(include_usage=True))
            for seed in (42, 42, None, None):
                query = dict(body)
                if seed is not None:
                    query["seed"] = seed
                start = time.monotonic()
                counters = usage(http, query)
                cached = (counters.get("prompt_tokens_details") or {}).get("cached_tokens")
                print(json.dumps(dict(stream=stream, seed=seed, prompt=counters["prompt_tokens"],
                                      cached=cached, completion=counters["completion_tokens"],
                                      seconds=round(time.monotonic() - start, 3))), flush=True)


if __name__ == "__main__":
    main()
