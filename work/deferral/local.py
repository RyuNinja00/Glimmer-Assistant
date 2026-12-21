"""Run a disposable, authenticated llama.cpp process for the Workshop benchmark."""
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time

import psutil
import requests


class Client:
    def __init__(self, port, token):
        self.url = f"http://127.0.0.1:{port}"
        self.session = requests.Session()
        self.session.trust_env = False
        self.session.headers["Authorization"] = "Bearer " + token

    def request(self, path, data=None):
        r = self.session.request("POST" if data else "GET", self.url + path,
                                 json=data, timeout=120, allow_redirects=False)
        if r.status_code != 200:
            raise RuntimeError(f"{path} returned {r.status_code}: {r.text[:200]}")
        return r.json()

    @lru_cache(maxsize=512)
    def count(self, text):
        return len(self.request("/tokenize", {"content": text, "add_special": False})["tokens"])

    def chat(self, messages, tools, cache=True):
        return self.request("/v1/chat/completions", dict(
            model="glimmer", messages=messages, tools=tools, temperature=0.15,
            seed=42, reasoning_effort="medium", max_tokens=384, cache_prompt=cache))


@contextmanager
def local_model(model, binary, context, layers):
    if not model.is_file() or not binary.is_file():
        raise FileNotFoundError("Supply the GGUF and llama-server executable.")
    if psutil.virtual_memory().available < model.stat().st_size + 3 * 2**30:
        raise RuntimeError("Insufficient free system memory for a separate benchmark.")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    args = [str(binary), "-m", str(model), "--alias", "glimmer", "--offline",
            "--host", "127.0.0.1", "--port", str(port), "--no-agent", "--no-webui",
            "--no-mmproj", "--jinja", "--reasoning-effort", "medium", "--spec-type", "none",
            "-ngl", str(layers), "-c", str(context), "-np", "1", "-fa", "on",
            "-b", "2048", "-ub", "512", "-ctk", "q8_0", "-ctv", "q8_0",
            "--cache-ram", "0", "--fit", "off"]
    token = secrets.token_hex(32)
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_")}
    torch_lib = Path(sys.prefix) / "Lib/site-packages/torch/lib"
    if torch_lib.is_dir():
        env["PATH"] = str(torch_lib) + os.pathsep + env["PATH"]
    devices = subprocess.check_output([str(binary), "--list-devices"], env=env,
                                      stderr=subprocess.STDOUT, text=True, timeout=20)
    if layers and "CUDA0:" not in devices:
        raise RuntimeError("CUDA unavailable. Check the llama.cpp and CUDA libraries.")
    print(devices.strip(), flush=True)
    env["LLAMA_API_KEY"] = token
    client = Client(port, token)
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(args, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            deadline = time.monotonic() + 150
            while proc.poll() is None and time.monotonic() < deadline:
                try:
                    if client.request("/health").get("status") == "ok":
                        break
                except (requests.RequestException, RuntimeError):
                    pass
                time.sleep(0.5)
            else:
                log.seek(0)
                raise RuntimeError(log.read().decode(errors="replace")[-900:].replace(token, "[private]"))
            if client.request("/props")["default_generation_settings"]["n_ctx"] != context:
                raise RuntimeError("The server selected a different context length")
            yield client
        finally:
            client.session.close()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
