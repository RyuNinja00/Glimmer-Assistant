"""Install the two pinned Qwen vision files. Never write a chat profile or vision settings."""
import hashlib
import os
from pathlib import Path
import shutil
import sys

WORK = Path(__file__).resolve().parent
ROOT = WORK.parent
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(ROOT / "outputs/Glimmer-Studio"))

import requests
import vision_worker
from windows_model import request

REVISION = "52d6c8ffea26cc873ac5ad116f8631268d7eb503"
REPO = "https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF"
FILES = {
    "Qwen3VL-2B-Instruct-Q4_K_M.gguf": (1107409952, "089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae"),
    "mmproj-Qwen3VL-2B-Instruct-F16.gguf": (819394848, "c3d5afbef5287953acd57b4043d2269456e5761a4eaccb3b71b062996970aea5"),
}
PROMPT = ("Add on-demand Qwen vision on CPU? Download up to 1.93 GB from Qwen on Hugging Face. "
          "Your chat model stays unchanged.")


class SetupError(RuntimeError):
    pass


def regular(path, directory=False):
    if (path.is_symlink() or getattr(path, "is_junction", lambda: False)() or path.resolve() != path
            or (path.exists() and not (path.is_dir() if directory else
                                       path.is_file() and path.stat().st_nlink == 1))):
        raise SetupError("Check Models and Vision settings for links or unusual files. No linked files were changed.")
    return path


def configuration(root):
    regular(root, True)
    settings = regular(root / "outputs/Glimmer-Studio/Vision settings.json")
    cfg = vision_worker.load_settings(settings)
    if cfg["enabled"] == "off":
        return "Vision is disabled in your settings. Kept that choice."
    if (cfg["backend"] != "llama_server" or cfg["device"] != "cpu"
            or any(cfg[k] for k in ("endpoint_url", "model_path", "mmproj_path"))):
        return "Kept your existing vision configuration."
    models = regular(root / "Models", True)
    dest = regular(models / "Vision", True)
    if dest.exists() and any(p.name not in FILES for p in dest.iterdir() if p.suffix.lower() == ".gguf"):
        return "Kept your existing vision files. See Setup help to change models."
    return cfg


def valid(path, size, digest):
    if regular(path).stat().st_size != size:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def receive(session, path, name, size, report):
    # Partial downloads never have a .gguf extension or enter the discovery folder.
    offset = path.stat().st_size if path.exists() else 0
    if offset >= size:
        return
    url = f"{REPO}/resolve/{REVISION}/{name}?download=true"
    with request(session, url, offset) as response:
        if response.status_code == 200:
            # A CDN can ignore Range. Never append a full response to a partial file.
            offset = 0
        elif (response.status_code != 206 or
              response.headers.get("Content-Range") != f"bytes {offset}-{size-1}/{size}"):
            raise SetupError("Qwen download interrupted. Check your connection and retry.")
        if response.headers.get("Content-Length") not in (None, str(size-offset)):
            raise SetupError("Unexpected Qwen download size. Retry later.")
        if shutil.disk_usage(path.parent).free < size-offset + 250_000_000:
            raise SetupError("Not enough free space. Free 2.2 GB on the installation drive and retry.")
        last = -1
        regular(path)
        with path.open("ab" if offset else ("wb" if path.exists() else "xb")) as output:
            for block in response.iter_content(1024*1024):
                offset += len(block)
                if offset > size:
                    raise SetupError("Qwen download exceeded the expected size. Retry later.")
                output.write(block)
                pct = offset * 100 // size
                if pct != last:
                    report(f"Downloading Qwen {('projector' if name.startswith('mmproj') else 'model')}  {pct}%")
                    last = pct
    if offset != size:
        raise SetupError("Qwen download interrupted. Retry to resume.")


def install(root, session, report=print):
    cfg = configuration(root)
    if isinstance(cfg, str):
        return cfg
    models = root / "Models"
    dest = models / "Vision"
    pending = {}
    remaining = 0
    for name, (size, digest) in FILES.items():
        target = regular(dest / name)
        if target.exists():
            report("Checking existing Qwen files...")
            if not valid(target, size, digest):
                raise SetupError("A Qwen file in Models/Vision did not verify. Keep a copy elsewhere and retry.")
            continue
        partial = regular(models / (name + ".partial"))
        pending[name] = partial
        remaining += max(0, size - (partial.stat().st_size if partial.exists() else 0))
    if remaining and shutil.disk_usage(root).free < remaining + 250_000_000:
        raise SetupError("Not enough free space. Free 2.2 GB on the installation drive and retry.")
    if pending:
        models.mkdir(exist_ok=True)
    for name, partial in pending.items():
        size, digest = FILES[name]
        report("Preparing Qwen vision on CPU...")
        receive(session, partial, name, size, report)
        report("Checking Qwen against its published SHA-256...")
        if not valid(partial, size, digest):
            # Discard only the failed installer partial. Never replace an installed file.
            regular(partial).unlink()
            raise SetupError("Qwen checksum failed. Retry to download a fresh copy.")
    if configuration(root) != cfg:
        raise SetupError("Vision settings or models changed during setup. Check them before retrying.")
    if pending:
        dest.mkdir(exist_ok=True)
        # Both downloads passed verification before either becomes discoverable.
        # A timed-out operation or a retry can finish a pair with just one file missing.
        for name, partial in pending.items():
            target = regular(dest / name)
            if target.exists():
                raise SetupError("A vision file appeared during setup. Retry to check it.")
            regular(partial).rename(target)
    if vision_worker.discover_model_pair(cfg, dest) != tuple(dest / name for name in FILES):
        raise SetupError("Could not confirm the Qwen pair. Check Models/Vision.")
    if not vision_worker.find_llama_server(cfg):
        raise SetupError("Qwen files verified. Finish Unsloth Studio setup to enable vision.")
    return "Qwen vision is ready on demand (CPU)."


def setup(root, report=print):
    try:
        with requests.Session() as session:
            session.trust_env = False
            return install(root, session, report)
    except SetupError:
        raise
    except requests.RequestException as exc:
        raise SetupError("Qwen download stopped. Check your connection and retry to resume.") from exc
    except (ValueError, OSError, RuntimeError) as exc:
        raise SetupError("Check Vision settings, disk space and folder access, then retry Qwen.") from exc


def offer(root, ask):
    try:
        if ask(PROMPT):
            print(setup(root))
    except (EOFError, SetupError) as exc:
        print("Optional Qwen setup skipped.", str(exc), "Run Install Glimmer.cmd again to retry.")


if __name__ == "__main__":
    if sys.argv[1:] != ["--download"]:
        sys.exit("Use the Qwen vision option in Glimmer Workshop setup.")
    try:
        print(setup(ROOT))
    except SetupError as exc:
        sys.exit(str(exc))
