"""Run Unsloth Studio in a fresh temporary Windows profile for a single experiment."""
from contextlib import contextmanager
import gc
from pathlib import Path
import os
import socket
import subprocess
import sys
import tempfile
import time

import psutil
import requests

HERE = Path(__file__).resolve().parent
BACKEND = Path(sys.prefix) / "Lib/site-packages/studio/backend"
BINARY = Path.home() / ".unsloth/llama.cpp/build/bin/Release/llama-server.exe"


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Studio:
    def __init__(self):
        self.base = f"http://127.0.0.1:{port()}"
        self.session = requests.Session()
        self.session.trust_env = False

    def call(self, path, data=None, method=None, **options):
        r = self.session.request(method or ("GET" if data is None else "POST"), self.base + path,
                                 json=data, timeout=240, allow_redirects=False, **options)
        if not r.ok:
            raise RuntimeError(f"{path.split('?')[0]} failed, HTTP {r.status_code}")
        return r if options.get("stream") else r.json()

    def load(self, model):
        if not model.is_file() or model.suffix.lower() != ".gguf":
            raise ValueError("Supply a local GGUF")
        if any(p.info["name"] == "llama-server.exe" for p in psutil.process_iter(["name"])):
            raise RuntimeError("Another llama-server is active. Use an idle GPU.")
        if psutil.virtual_memory().available < model.stat().st_size + 3 * 2**30:
            raise RuntimeError("Insufficient available RAM for another model")
        self.call("/api/inference/load", dict(model_path=str(model.resolve()), max_seq_length=49152,
                  gpu_memory_mode="manual", gpu_layers=53, n_cpu_moe=0, n_parallel=1,
                  cache_type_kv="q8_0", disable_vision=True, speculative_type="off"))
        status = self.call("/api/inference/status")
        self.model = status["active_model"]
        self.profile = {k:status.get(k) for k in ("context_length", "gpu_layers", "parallel_slots",
                                                 "cache_type_kv", "disable_vision", "speculative_type")}
        print("Loaded", self.profile, flush=True)
        if not self.model or list(self.profile.values())[:5] != [49152, 53, 1, "q8_0", True]:
            raise RuntimeError("Unexpected model configuration")


@contextmanager
def isolated():
    # The API client and child backend must agree on a private, empty home.
    if "unsloth_cli.commands.start" in sys.modules:
        raise RuntimeError("Start a fresh Python process before importing Unsloth Studio")
    with tempfile.TemporaryDirectory(prefix="glimmer-trial-") as directory:
        root = Path(directory).resolve()
        studio = root / ".unsloth/studio"
        studio.mkdir(parents=True)
        env = os.environ.copy()
        try:
            for k in list(os.environ):
                if k.startswith(("UNSLOTH_", "LLAMA_", "HF_", "STUDIO_")):
                    del os.environ[k]
            os.environ.update(USERPROFILE=str(root), HOME=str(root), UNSLOTH_STUDIO_HOME=str(studio),
                APPDATA=str(root/"Roaming"), LOCALAPPDATA=str(root/"Local"), HF_HOME=str(root/"hf"),
                HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1",
                LLAMA_SERVER_PATH=str(BINARY), PYTHONUTF8="1",
                PATH=str(Path(sys.prefix)/"Lib/site-packages/torch/lib")+os.pathsep+env["PATH"])
            from unsloth_cli.commands import start as cli
            if cli._key_cache_path().resolve().is_relative_to(root) is False or Path.home() != root:
                raise RuntimeError("Temporary client home was not selected")
            client = Studio()
            args = [sys.executable, "-I", "-B", "-X", "utf8", str(BACKEND / "run.py"),
                    "--host", "127.0.0.1", "--port", client.base.rsplit(":", 1)[1],
                    "--no-cloudflare", "--silent"]
            with tempfile.TemporaryFile() as log:
                proc = subprocess.Popen(args, cwd=root, stdin=subprocess.DEVNULL, stdout=log,
                                        stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)
                try:
                    deadline = time.monotonic() + 100
                    while proc.poll() is None and time.monotonic() < deadline:
                        try:
                            if client.session.get(client.base+"/api/health", timeout=2, allow_redirects=False).ok:
                                break
                        except requests.RequestException:
                            pass
                        time.sleep(0.5)
                    else:
                        log.seek(0)
                        errors = [s for s in log.read().decode(errors="replace").splitlines()
                                  if any(t in s.lower() for t in ("error", "exception", "fail", "missing"))]
                        raise RuntimeError(f"Temporary backend startup failed ({proc.poll()}). " + str(errors[-3:])[:450])
                    if not cli.verify_studio_identity(client.base):
                        raise RuntimeError("Unverified temporary backend")
                    token = cli._agent_api_key(client.base, None)
                    client.session.headers["Authorization"] = "Bearer " + token
                    if client.call("/api/inference/status").get("active_model"):
                        raise RuntimeError("Expected an empty model slot")
                    print("Isolated Unsloth Studio ready", flush=True)
                    yield client, root
                finally:
                    if proc.poll() is None and "Authorization" in client.session.headers:
                        try:
                            client.session.post(client.base+"/api/shutdown", timeout=5, allow_redirects=False)
                            proc.wait(timeout=12)
                        except (requests.RequestException, subprocess.TimeoutExpired):
                            pass
                    cli._shutdown_server(proc)
                    client.session.close()
        finally:
            os.environ.clear()
            os.environ.update(env)
            # On Windows a pending SQLite cycle in the local client can hold
            # auth.db open past backend shutdown. Release it before cleanup.
            gc.collect()
