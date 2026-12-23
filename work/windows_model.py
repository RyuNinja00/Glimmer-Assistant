"""Optional, user-selected Windows downloads. No Hub account or stored access token."""
from pathlib import Path
import hashlib
import shutil
import time
from urllib.parse import urlsplit, urljoin

REPO = "AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF"
REVISION = "f20fac75066605b274f66f86defa22bc4533fe5f"
FILES = {
    "IQ4_XS": (15_218_454_464, "be1dfc821e7e89b16e372dff19dd22302385d3dde77ecf9c0e4290695734f9c7"),
    "IQ3_XXS": (11_142_406_592, "ea4ebcef8c4090f1680733495f98aff51dd2eb3728f2d6b9b34c7a1b1d3e81d9"),
}


# The tested 12 GB profile. Unsloth Studio hides all tools behind a search step when their
# list passes 10% of the window, so smaller sizes also make the assistant slower and less able.
CONTEXTS = (49152, 32768, 16384)


def options(path, context=CONTEXTS[0]):
    # Leave placement to Unsloth Studio. This does not replace the tuned 4070 Ti profile.
    return dict(model_path=str(path), max_seq_length=context, gpu_memory_mode="auto",
                n_parallel=1, cache_type_kv="q8_0", disable_vision=True, speculative_type="auto")


def request(session, url, offset):
    # The publisher redirects public files to its storage CDN. Never attach account credentials.
    for _ in range(6):
        host = urlsplit(url)
        if (host.scheme != "https" or host.port not in (None, 443) or host.username is not None
                or not (host.hostname == "huggingface.co" or
                        (host.hostname or "").endswith((".huggingface.co", ".hf.co")))):
            raise RuntimeError("Unexpected model download location. Check the release page.")
        response = session.get(url, headers={"Range": f"bytes={offset}-", "Accept-Encoding": "identity"},
                               timeout=(15, 90), stream=True, allow_redirects=False)
        if not response.is_redirect:
            return response
        url = urljoin(url, response.headers["Location"])
        response.close()
    raise RuntimeError("Too many download redirects. Retry later.")


def download(directory, quant, session):
    size, wanted = FILES[quant]
    name = f"Muse-Glimmer-1.5-30B-Uncensored-{quant}.gguf"
    target = directory/name
    partial = target.with_suffix(".partial")
    directory.mkdir(exist_ok=True)
    for p in (directory, target, partial):
        if p.resolve() != p or p.is_symlink() or p.is_junction() or (p.is_file() and p.stat().st_nlink != 1):
            raise RuntimeError("The model folder contains a redirected path. Use a regular local folder.")
    candidate = target if target.exists() else partial
    offset = candidate.stat().st_size if candidate.exists() else 0
    if candidate == partial and offset < size:
        if shutil.disk_usage(directory).free < size - offset + 1_000_000_000:
            raise RuntimeError(f"Free up {(size-offset)/1e9+1:.1f} GB on the installation drive and retry.")
        url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{name}"
        print(f"Downloading {quant} from Hugging Face ({size/1e9:.1f} GB)...")
        with request(session, url, offset) as response:
            if response.status_code == 200:
                if offset:
                    raise RuntimeError("Download resume unavailable. Retry later or rename the .partial file in Models to start over.")
            elif (response.status_code != 206 or
                  response.headers.get("Content-Range") != f"bytes {offset}-{size-1}/{size}"):
                raise RuntimeError("Could not resume the model download. Check your connection and retry.")
            last = -1
            with partial.open("ab" if offset else "xb") as f:
                for block in response.iter_content(1024*1024):
                    offset += len(block)
                    if offset > size:
                        raise RuntimeError("Unexpected model size. Check the release page.")
                    f.write(block)
                    pct = offset*100//size
                    if last != pct:
                        print(f"Downloading {quant}   {pct}%   ({offset/1e9:.1f} of {size/1e9:.1f} GB)")
                        last = pct
    if offset < size and candidate == partial:
        raise RuntimeError("Download interrupted. Retry to continue where it stopped.")
    print(f"Checking the {quant} model against its published SHA-256...")
    with candidate.open("rb") as f:
        if offset != size or hashlib.file_digest(f, "sha256").hexdigest() != wanted:
            raise RuntimeError(f"Model check failed. Rename {candidate.name} in Models and retry for a fresh copy.")
    if candidate == partial:
        partial.rename(target)
    return target


def ensure(admin, root, selection, ask):
    if admin.profile().get("active_model"):
        print("Keeping the model already loaded in Unsloth Studio.")
        return
    if selection == "current":
        raise RuntimeError("Load a model in Unsloth Studio and retry, or choose a Glimmer download.")
    size, _ = FILES[selection]
    name = f"Muse-Glimmer-1.5-30B-Uncensored-{selection}"
    directory = root/"Models"
    if not (directory/(name+".gguf")).is_file() and not ask(
            f"Download {name}.gguf from AtomicChat on Hugging Face? The file is {size/1e9:.1f} GB. "
            "It stays on this PC. Review the model card and license using the Model details link."):
        raise RuntimeError("Download declined. Choose your own loaded model or retry when ready.")
    import requests
    try:
        with requests.Session() as session:
            session.trust_env = False
            path = download(directory, selection, session)
    except (requests.RequestException, OSError) as exc:
        raise RuntimeError("Model download stopped. Check internet access, disk space and write access, then retry.") from exc
    if admin.profile().get("active_model"):
        print("A model was loaded during setup. Keeping it unchanged.")
        return
    # A PC that cannot fit the first size gets a smaller one.
    for context in CONTEXTS:
        print(f"Loading {selection} in Unsloth Studio with {context:,} tokens of context. This can take a few minutes...")
        try:
            admin.req("POST", "/api/inference/load", json=options(path, context))
            break
        except requests.Timeout:
            print("Waiting for Unsloth Studio to finish loading...")
            break
        except requests.RequestException as exc:
            if context == CONTEXTS[-1]:
                raise RuntimeError("Unsloth Studio could not load the model. Close GPU-heavy apps or try the smaller IQ3_XXS option.") from exc
            print("That did not fit. Trying a smaller context.")
    for _ in range(30):
        state = admin.profile()
        if state.get("active_model"):
            break
        time.sleep(2)
    active = state.get("active_model")
    if not active or Path(active).name.removesuffix(".gguf") != name:
        raise RuntimeError("Could not confirm the selected model. Check Unsloth Studio, then retry with your loaded model.")
    print(f"Loaded {selection}. Context reported by Unsloth Studio: {state.get('context_length')} tokens.")
