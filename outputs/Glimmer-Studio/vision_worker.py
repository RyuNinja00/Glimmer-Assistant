"""Low-latency on-demand local vision worker for Glimmer Workshop.

Runs an isolated, loopback-only local vision backend (default: CPU-only llama-server
with GPU offload disabled) that starts lazily on first request, stays
warm across follow-up calls, overlaps startup with browser image fetches via
prewarm_async(), and unloads automatically after an idle TTL.

Never alters Unsloth Studio's active text model profile or sends images to remote hosts.
"""
from collections import OrderedDict
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
import argparse
import atexit
import base64
import hashlib
import http.client
import io
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

from PIL import Image, ImageOps, ImageStat

D = Path(__file__).resolve().parent
ROOT = D.parent.parent
SETTINGS_PATH = D / 'Vision settings.json'
MODELS_DIR = ROOT / 'Models' / 'Vision'
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

MAX_IMAGE_PIXELS = 16_000_000
MAX_QUESTION_CHARS = 300
MAX_BATCH_FILES = 4
CACHE_CAPACITY = 128
LARGE_CPU_MODEL_BYTES = 6_000_000_000

DETAIL_PROFILES = {
    'fast': {'max_edge': 448, 'jpeg_quality': 82, 'max_tokens': 160},
    'balanced': {'max_edge': 768, 'jpeg_quality': 88, 'max_tokens': 320},
    'high': {'max_edge': 1280, 'jpeg_quality': 92, 'max_tokens': 640},
}

DEFAULT_SETTINGS = {
    'enabled': 'auto',
    'backend': 'llama_server',
    'llama_server_path': '',
    'model_path': '',
    'mmproj_path': '',
    'endpoint_url': '',
    'device': 'cpu',
    'gpu_device': '',
    'gpu_layers': 0,
    'threads': 0,
    'batch_threads': 0,
    'ctx_size': 2048,
    'idle_ttl_seconds': 300,
    'default_detail': 'fast',
    'request_timeout_seconds': 60,
    'startup_timeout_seconds': 120,
}

SYSTEM_PROMPTS = {
    'describe': (
        'Describe only what is clearly visible in this image concisely and objectively. '
        'Do not invent unreadable text or unseen details. Say "uncertain" if something is unclear.'
    ),
    'verify': (
        'Answer the question using only visible evidence. First state what you actually see, '
        'including the relevant count or attribute. Then on a new line write exactly one verdict: '
        '"Answer: Yes" if the claim is correct, "Answer: No" if contradicted, or '
        '"Answer: Uncertain" if the evidence is missing, unreadable or ambiguous. Never guess hidden details.'
    ),
    'ocr': (
        'Transcribe clearly legible text visible in this image faithfully, preserving numbers, units, and line breaks. '
        'Mark illegible portions as [unclear] instead of guessing.'
    ),
    'ui': (
        'Inspect this interface screenshot objectively. Report visible layout, text readability, '
        'any clipped/overlapping/misaligned elements, and key controls. Say "uncertain" for illegible details.'
    ),
}

PROVENANCE_NOTE = (
    'Local vision worker observation (separate from main text model). '
    'Verify critical text, numbers, or measurements independently.'
)

UNAVAILABLE_GUIDANCE = (
    'Local vision model is not configured yet. Deterministic pixel stats were returned without visual inspection. '
    'To enable on-demand CPU vision, place a small multimodal GGUF and its mmproj GGUF '
    '(e.g., Qwen3.5-2B, Qwen3-VL-2B, or Gemma-4-E2B) in Models/Vision or run Vision settings.cmd.'
)


def default_threads():
    cores = os.cpu_count() or 4
    decode_threads = max(2, min(8, cores // 2))
    batch_threads = max(decode_threads, min(12, max(2, cores - 2)))
    return decode_threads, batch_threads


def load_settings(path=None):
    target = Path(path) if path else SETTINGS_PATH
    cfg = dict(DEFAULT_SETTINGS)
    if target.is_file():
        raw = json.loads(target.read_bytes())
        if not isinstance(raw, dict):
            raise ValueError('Vision settings must be a JSON object')
        for key in DEFAULT_SETTINGS:
            if key in raw:
                cfg[key] = raw[key]
    validate_settings(cfg)
    return cfg


def validate_settings(cfg):
    if cfg['enabled'] not in ('auto', 'on', 'off'):
        raise ValueError('enabled must be auto, on, or off')
    if cfg['backend'] not in ('llama_server', 'openai_loopback'):
        raise ValueError('backend must be llama_server or openai_loopback')
    if cfg['device'] not in ('cpu', 'gpu'):
        raise ValueError('device must be cpu or gpu')
    if cfg['default_detail'] not in DETAIL_PROFILES:
        raise ValueError('default_detail must be fast, balanced, or high')
    for key in ('llama_server_path', 'model_path', 'mmproj_path', 'endpoint_url', 'gpu_device'):
        if not isinstance(cfg[key], str) or len(cfg[key]) > 512:
            raise ValueError(f'Invalid string setting: {key}')
    if cfg['endpoint_url']:
        parse_loopback_endpoint(cfg['endpoint_url'])
    for key, low, high in (
        ('gpu_layers', 0, 999),
        ('threads', 0, 128),
        ('batch_threads', 0, 128),
        ('ctx_size', 512, 16384),
        ('idle_ttl_seconds', 0, 3600),
        ('request_timeout_seconds', 5, 300),
        ('startup_timeout_seconds', 5, 180),
    ):
        val = cfg[key]
        if not isinstance(val, int) or isinstance(val, bool) or not (low <= val <= high):
            raise ValueError(f'{key} must be an integer between {low} and {high}')
    return cfg


def save_settings(cfg, path=None):
    target = Path(path) if path else SETTINGS_PATH
    merged = dict(DEFAULT_SETTINGS)
    merged.update(cfg)
    validate_settings(merged)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', delete=False, dir=target.parent, encoding='utf8') as handle:
            tmp = Path(handle.name)
            json.dump(merged, handle, indent=2)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return merged


def parse_loopback_endpoint(url):
    """Enforce strictly loopback-only HTTP endpoints. Never send local images over a network."""
    u = urlsplit(url.strip())
    if u.scheme != 'http' or u.username is not None or u.password is not None:
        raise ValueError('Vision endpoint must be a plain loopback http://127.0.0.1:<port> URL')
    host = (u.hostname or '').lower()
    if host not in ('127.0.0.1', 'localhost'):
        raise ValueError('Vision endpoint must use loopback host 127.0.0.1 or localhost only')
    if not u.port or not (1024 <= u.port <= 65535):
        raise ValueError('Vision endpoint must specify a local port between 1024 and 65535')
    base_path = u.path.rstrip('/')
    if base_path.endswith('/v1'):
        base_path = base_path[:-3]
    return '127.0.0.1', u.port, base_path


def file_identity(path):
    stat = path.stat()
    return f"{path}:{stat.st_size}:{stat.st_mtime_ns}"


def find_llama_server(cfg):
    explicit = cfg.get('llama_server_path', '').strip()
    if explicit:
        p = Path(explicit).expanduser()
        return p if p.is_file() else None
    exe_names = ('llama-server.exe', 'llama-server') if os.name == 'nt' else ('llama-server', 'llama-server.exe')
    roots = [
        ROOT / 'work' / 'vision',
        Path.home() / '.unsloth' / 'llama.cpp',
        Path.home() / '.unsloth' / 'studio',
    ]
    for base in roots:
        if not base.is_dir():
            continue
        for name in exe_names:
            direct = base / name
            if direct.is_file():
                return direct
        try:
            for name in exe_names:
                for hit in sorted(base.rglob(name)):
                    if hit.is_file():
                        return hit
        except OSError:
            continue
    for name in exe_names:
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def discover_model_pair(cfg, models_dir=None):
    explicit_model = cfg.get('model_path', '').strip()
    explicit_mmproj = cfg.get('mmproj_path', '').strip()
    if explicit_model or explicit_mmproj:
        mp = Path(explicit_model).expanduser() if explicit_model else None
        vp = Path(explicit_mmproj).expanduser() if explicit_mmproj else None
        return (mp if mp and mp.is_file() else None), (vp if vp and vp.is_file() else None)
    search_dir = Path(models_dir) if models_dir else MODELS_DIR
    if not search_dir.is_dir():
        return None, None
    ggufs = sorted(p for p in search_dir.glob('*.gguf') if p.is_file() and not p.is_symlink())
    mmprojs = [p for p in ggufs if 'mmproj' in p.name.lower()]
    models = [p for p in ggufs if 'mmproj' not in p.name.lower()]
    if len(models) == 1 and len(mmprojs) == 1:
        return models[0], mmprojs[0]
    return (models[0] if models else None), (mmprojs[0] if mmprojs else None)


def analyze_image_bytes(data):
    """Deterministic Pillow analysis: format, dimensions, transparency, blank detection."""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise ValueError('Empty image data')
    raw = bytes(data)
    sha256 = hashlib.sha256(raw).hexdigest()
    try:
        with Image.open(io.BytesIO(raw)) as im:
            fmt = (im.format or '').upper()
            if fmt not in ('JPEG', 'PNG', 'WEBP', 'GIF', 'AVIF', 'BMP', 'ICO'):
                raise ValueError(f'Unsupported image format: {fmt or "unknown"}')
            width, height = im.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise ValueError('Image dimensions out of supported range')
            im.load()
            mode = im.mode
            frames = getattr(im, 'n_frames', 1)
            rgba = im.convert('RGBA')
            alpha = rgba.getchannel('A')
            alpha_hist = alpha.histogram()
            total_px = width * height
            transparent_px = alpha_hist[0]
            opaque_px = total_px - transparent_px
            transparent_ratio = round(transparent_px / total_px, 4)
            is_fully_transparent = opaque_px == 0

            # Measure luminance and contrast on a small thumbnail for O(1) speed on huge images.
            sample = rgba.copy()
            sample.thumbnail((128, 128), Image.Resampling.BILINEAR)
            bg = Image.new('RGB', sample.size, (128, 128, 128))
            bg.paste(sample.convert('RGB'), mask=sample.getchannel('A'))
            gray = bg.convert('L')
            stat = ImageStat.Stat(gray)
            mean_lum = round(stat.mean[0], 1)
            contrast = round(stat.stddev[0], 2)
            extrema = gray.getextrema()
            is_uniform_blank = is_fully_transparent or (extrema[0] == extrema[1])
    except ValueError:
        raise
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid or unreadable image file') from exc

    return {
        'sha256': sha256,
        'format': fmt,
        'mode': mode,
        'width': width,
        'height': height,
        'bytes': len(raw),
        'aspect_ratio': round(width / height, 3),
        'animated': frames > 1,
        'frames': frames,
        'has_alpha': 'A' in mode or 'transparency' in im.info,
        'transparent_ratio': transparent_ratio,
        'opaque_pixels': opaque_px,
        'is_fully_transparent': is_fully_transparent,
        'is_uniform_blank': is_uniform_blank,
        'mean_luminance': mean_lum,
        'contrast_stddev': contrast,
    }


def preprocess_for_vision(data, detail='fast'):
    """Resize to detail budget, composite alpha on neutral gray, strip EXIF, encode compact JPEG."""
    profile = DETAIL_PROFILES[detail]
    max_edge = profile['max_edge']
    quality = profile['jpeg_quality']
    t0 = time.monotonic()
    with Image.open(io.BytesIO(data)) as im:
        if getattr(im, 'is_animated', False):
            im.seek(0)
        im = ImageOps.exif_transpose(im)
        rgba = im.convert('RGBA')
        orig_w, orig_h = rgba.size
        if max(orig_w, orig_h) > max_edge:
            rgba.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
        # Composite alpha onto neutral gray so dark or white transparent icons stay visible.
        canvas = Image.new('RGB', rgba.size, (128, 128, 128))
        canvas.paste(rgba.convert('RGB'), mask=rgba.getchannel('A'))
        out = io.BytesIO()
        canvas.save(out, format='JPEG', quality=quality, optimize=True)
        encoded = out.getvalue()
        resized = list(canvas.size)
    return encoded, 'image/jpeg', resized, round((time.monotonic() - t0) * 1000, 2)


def _free_loopback_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def verification_verdict(text):
    # Free-form observations can contain "yes" or "no". Read only a standalone
    # final answer. Older local endpoints may still emit the leading label.
    lines = [re.sub(r"(?i)^verdict:\s*(?=answer:)", "", line.strip().replace("**", ""))
             for line in text.strip().splitlines()]
    answers = [line for line in lines if line.casefold().startswith("answer:")]
    if answers:
        if len(answers) != 1 or answers[0] != lines[-1]:
            return "uncertain"
        value = answers[0].partition(":")[2].strip().casefold().rstrip(".")
        return {"yes": "match", "no": "mismatch"}.get(value, "uncertain")
    match = re.match(r"^(match|mismatch|uncertain)\b", text.lstrip("* ").casefold())
    return match[1] if match else "uncertain"


def _wants_blank_inspection(question):
    return bool(re.search(r'(?i)\b(transparent|blank|empty|pixel|1x1|alpha|solid|color|colour|placeholder)\b', question or ''))


class VisionManager:
    """Thread-safe warm-on-demand loopback vision worker with idle auto-unload and LRU cache."""

    def __init__(self, settings_path=None, models_dir=None):
        self.settings_path = Path(settings_path) if settings_path else SETTINGS_PATH
        self.models_dir = Path(models_dir) if models_dir else MODELS_DIR
        self._lock = threading.RLock()
        self._proc = None
        self._port = None
        self._api_key = None
        self._fingerprint = None
        self._model_label = ''
        self._ready_event = None
        self._start_error = ''
        self._last_used = 0.0
        self._active_requests = 0
        self._managed_active_requests = 0  # current generation only
        self._warming = False
        self._generation = 0
        self._stop_failed = False
        self._last_stopped_pid = None
        self._last_error = ''
        self._last_load_ms = 0.0
        self._cache = OrderedDict()
        self._watchdog_started = False
        atexit.register(self.unload)

    def _cfg(self):
        return load_settings(self.settings_path)

    def _resolve_target(self, cfg):
        if cfg['enabled'] == 'off':
            return dict(ready=False, state='disabled', reason='Local vision is disabled in Vision settings.json.')
        if cfg['backend'] == 'openai_loopback' or cfg['endpoint_url']:
            if not cfg['endpoint_url']:
                return dict(ready=False, state='unconfigured', reason='endpoint_url is empty for openai_loopback backend.')
            host, port, base_path = parse_loopback_endpoint(cfg['endpoint_url'])
            fp = f'endpoint:{host}:{port}{base_path}'
            return dict(ready=True, kind='endpoint', host=host, port=port, base_path=base_path,
                        fingerprint=fp, model_label=cfg['endpoint_url'])
        binary = find_llama_server(cfg)
        model_path, mmproj_path = discover_model_pair(cfg, self.models_dir)
        missing = []
        if not binary:
            missing.append('llama-server binary (install Unsloth Studio or set llama_server_path)')
        if not model_path:
            missing.append(f'vision GGUF model in {self.models_dir.name} or model_path')
        if not mmproj_path:
            missing.append(f'matching mmproj GGUF in {self.models_dir.name} or mmproj_path')
        if missing:
            return dict(ready=False, state='unconfigured', reason='Missing: ' + '; '.join(missing),
                        binary=str(binary) if binary else '', model=str(model_path) if model_path else '',
                        mmproj=str(mmproj_path) if mmproj_path else '')
        t_dec, t_bat = default_threads()
        threads = cfg['threads'] or t_dec
        batch_threads = cfg['batch_threads'] or t_bat
        fp = '|'.join((
            file_identity(binary), file_identity(model_path), file_identity(mmproj_path), cfg['device'],
            cfg['gpu_device'], str(cfg['gpu_layers']), str(threads),
            str(batch_threads), str(cfg['ctx_size']),
        ))
        return dict(
            ready=True, kind='llama_server', binary=binary, model=model_path, mmproj=mmproj_path,
            device=cfg['device'], gpu_device=cfg['gpu_device'], gpu_layers=cfg['gpu_layers'],
            threads=threads, batch_threads=batch_threads, ctx_size=cfg['ctx_size'],
            fingerprint=fp, model_label=model_path.name,
        )

    def _build_command(self, target, port):
        cmd = [
            str(target['binary']),
            '--model', str(target['model']),
            '--mmproj', str(target['mmproj']),
            '--host', '127.0.0.1',
            '--port', str(port),
            '-c', str(target['ctx_size']),
            '-np', '1',
            '-t', str(target['threads']),
            '-tb', str(target['batch_threads']),
            '--no-warmup',
        ]
        if target['device'] == 'cpu':
            cmd.extend(['-ngl', '0', '--no-mmproj-offload'])
        else:
            ngl = target['gpu_layers'] if target['gpu_layers'] > 0 else 99
            cmd.extend(['-fa', 'on', '-ngl', str(ngl)])
            if target['gpu_device']:
                cmd.extend(['--device', target['gpu_device']])
        return cmd

    def _start_watchdog_locked(self):
        if self._watchdog_started:
            return
        self._watchdog_started = True

        def loop():
            while True:
                time.sleep(2.0)
                with self._lock:
                    if self._proc is None:
                        continue
                    if self._proc.poll() is not None or self._stop_failed:
                        self._cleanup_proc_locked()
                        continue
                    if self._ready_event is not None and not self._ready_event.is_set():
                        continue
                    try:
                        ttl = self._cfg()['idle_ttl_seconds']
                    except Exception:
                        ttl = DEFAULT_SETTINGS['idle_ttl_seconds']
                    if ttl > 0 and self._managed_active_requests == 0 and (time.monotonic() - self._last_used) >= ttl:
                        self._cleanup_proc_locked()

        t = threading.Thread(target=loop, name='glimmer-vision-watchdog', daemon=True)
        t.start()

    def _cleanup_proc_locked(self):
        proc = self._proc
        ev = self._ready_event
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if proc.poll() is None:
                # Do not lose the handle or claim release if the OS did not stop it.
                self._stop_failed = True
                self._last_error = 'Vision worker exit not confirmed; will retry cleanup.'
                if ev is not None:
                    ev.set()
                return False
            self._last_stopped_pid = proc.pid
        self._stop_failed = False
        self._proc = None
        self._port = None
        self._api_key = None
        self._fingerprint = None
        self._model_label = ''
        self._ready_event = None
        if ev is not None and not ev.is_set():
            ev.set()
        return True

    def _http_json(self, host, port, method, path, body=None, api_key=None, timeout=30):
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        try:
            headers = {'Accept': 'application/json'}
            if api_key:
                headers['Authorization'] = 'Bearer ' + api_key
            payload = None
            if body is not None:
                payload = json.dumps(body, ensure_ascii=False).encode('utf8')
                headers['Content-Type'] = 'application/json'
            conn.request(method, path, body=payload, headers=headers)
            resp = conn.getresponse()
            raw = resp.read(2_000_000)
            return resp.status, raw
        finally:
            conn.close()

    def _wait_ready(self, port, api_key, proc, timeout):
        deadline = time.monotonic() + timeout
        delay = 0.05
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f'Local vision worker exited during startup (code {proc.returncode})')
            try:
                status, _ = self._http_json('127.0.0.1', port, 'GET', '/health', api_key=api_key, timeout=1.5)
                if status == 200:
                    return
            except OSError:
                pass
            time.sleep(delay)
            delay = min(0.15, delay * 1.4)
        raise RuntimeError('Local vision worker timed out waiting for readiness')

    def _ensure_worker(self, cfg, target, generation=None):
        if target['kind'] == 'endpoint':
            return target['host'], target['port'], target['base_path'], None, False, 0.0
        wait_event = None
        t_wait_start = time.monotonic()
        with self._lock:
            if generation is not None and generation != self._generation:
                raise RuntimeError('Vision request cancelled by unload')
            if (self._proc is not None and self._proc.poll() is None and not self._stop_failed
                    and self._fingerprint == target['fingerprint']):
                if self._ready_event is None or self._ready_event.is_set():
                    self._last_used = time.monotonic()
                    return '127.0.0.1', self._port, '', self._api_key, False, 0.0
                # Another caller (e.g. prewarm_async) is already starting this exact worker.
                wait_event = self._ready_event
            else:
                if not self._cleanup_proc_locked():
                    raise RuntimeError('Previous vision worker is still running; retry unload.')
                port = _free_loopback_port()
                api_key = secrets.token_hex(24)
                cmd = self._build_command(target, port)
                env = {k: v for k, v in os.environ.items()
                       if k.upper() in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'USERPROFILE',
                                        'HOME', 'LOCALAPPDATA', 'APPDATA', 'CUDA_PATH', 'LD_LIBRARY_PATH')}
                if target['device'] == 'cpu':
                    env['CUDA_VISIBLE_DEVICES'] = '-1'
                env['LLAMA_API_KEY'] = api_key
                ready_ev = threading.Event()
                t0 = time.monotonic()
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd=target['binary'].parent,
                    env=env,
                    creationflags=NO_WINDOW,
                )
                self._proc = proc
                self._port = port
                self._api_key = api_key
                self._fingerprint = target['fingerprint']
                self._model_label = target['model_label']
                self._ready_event = ready_ev
                self._start_error = ''
                self._start_watchdog_locked()

        if wait_event is not None:
            if not wait_event.wait(timeout=cfg['startup_timeout_seconds']):
                raise RuntimeError('Timed out waiting for warming local vision worker')
            with self._lock:
                if (self._ready_event is not wait_event or self._start_error or self._stop_failed
                        or self._proc is None or self._proc.poll() is not None):
                    raise RuntimeError(self._start_error or 'Warming local vision worker failed to start')
                self._last_used = time.monotonic()
                waited_ms = round((time.monotonic() - t_wait_start) * 1000, 1)
                return '127.0.0.1', self._port, '', self._api_key, False, waited_ms

        try:
            self._wait_ready(port, api_key, proc, cfg['startup_timeout_seconds'])
            load_ms = round((time.monotonic() - t0) * 1000, 1)
            with self._lock:
                if self._proc is not proc or self._stop_failed:
                    ready_ev.set()
                    raise RuntimeError('Local vision worker was unloaded during startup')
                self._last_used = time.monotonic()
                self._last_load_ms = load_ms
                self._last_error = ''
                self._start_error = ''
                ready_ev.set()
            return '127.0.0.1', port, '', api_key, True, load_ms
        except Exception as exc:
            with self._lock:
                msg = str(exc)[:220]
                if self._proc is proc:
                    self._last_error = msg
                    self._start_error = msg
                    self._cleanup_proc_locked()
                else:
                    ready_ev.set()
            raise

    def request_generation(self):
        with self._lock:
            return self._generation

    def prewarm_async(self, request_generation=None):
        """Start loading the vision worker in a background thread to hide cold-start behind I/O."""
        generation = self.request_generation() if request_generation is None else request_generation
        try:
            cfg = self._cfg()
            target = self._resolve_target(cfg)
        except Exception:
            return False
        if not target.get('ready') or target.get('kind') != 'llama_server':
            return False
        with self._lock:
            if generation != self._generation:
                return False
            if (self._proc is not None and self._proc.poll() is None and not self._stop_failed
                    and self._fingerprint == target['fingerprint']):
                self._last_used = time.monotonic()
                return True
            if self._warming:
                return True
            self._warming = True

        def runner():
            try:
                self._ensure_worker(cfg, target, generation)
            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        self._last_error = str(exc)[:220]
            finally:
                with self._lock:
                    if generation == self._generation:
                        self._warming = False

        threading.Thread(target=runner, name='glimmer-vision-prewarm', daemon=True).start()
        return True

    def unload(self):
        with self._lock:
            self._generation += 1  # invalidate all managed work that started before unload
            self._managed_active_requests = 0
            self._warming = False
            pid = self._proc.pid if self._proc is not None else None
            was_running = self._proc is not None and self._proc.poll() is None
            confirmed = self._cleanup_proc_locked()
            return dict(unloaded=bool(was_running and confirmed),
                        worker_state='stopped' if confirmed else 'stop_unconfirmed',
                        process_id=pid, exit_confirmed=confirmed if pid is not None else None)

    def clear_cache(self):
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            return count

    def status(self):
        cfg = self._cfg()
        target = self._resolve_target(cfg)
        with self._lock:
            alive = self._proc is not None and self._proc.poll() is None
            idle_for = round(time.monotonic() - self._last_used, 1) if alive and self._last_used else None
            ttl = cfg['idle_ttl_seconds']
            ttl_remaining = round(max(0.0, ttl - idle_for), 1) if (alive and idle_for is not None and ttl > 0) else None
            starting = self._ready_event is not None and not self._ready_event.is_set()
            state = ('stop_unconfirmed' if alive and self._stop_failed else
                     'warming' if starting or self._warming else ('warm' if alive else 'stopped'))
            out = {
                'enabled': cfg['enabled'],
                'configured': bool(target.get('ready')),
                'worker_state': state,
                'process_id': self._proc.pid if alive else None,
                'last_stopped_pid': self._last_stopped_pid,
                'active_requests': self._active_requests,
                'managed_worker': bool(alive or (cfg['backend'] == 'llama_server' and not cfg['endpoint_url'])),
                'backend': target.get('kind', cfg['backend']),
                'device': cfg['device'],
                'vram_impact_main_gpu': ('CPU worker, no GPU offload requested' if cfg['device'] == 'cpu'
                                         else f"GPU worker ({cfg['gpu_device'] or 'default device'})")
                                         if target.get('kind') != 'endpoint' else 'Endpoint allocation unknown',
                'idle_ttl_seconds': ttl,
                'idle_expiry_enabled': ttl > 0,
                'idle_seconds': idle_for,
                'ttl_remaining_seconds': ttl_remaining,
                'default_detail': cfg['default_detail'],
                'cache_entries': len(self._cache),
                'last_load_ms': self._last_load_ms or None,
                'last_error': self._last_error or None,
                'models_dir': str(self.models_dir),
            }
            if out['managed_worker'] and cfg['device'] == 'gpu' and ttl == 0:
                out['residency_warning'] = ('GPU vision has no idle expiry; set a positive TTL or unload explicitly '
                                            'to release VRAM.')
            if target.get('ready'):
                out['model'] = 'local endpoint' if target['kind'] == 'endpoint' else target['model_label']
                if target['kind'] == 'llama_server':
                    out['binary'] = str(target['binary'])
                    out['threads'] = target['threads']
                    out['batch_threads'] = target['batch_threads']
                    try:
                        total_bytes = target['model'].stat().st_size + target['mmproj'].stat().st_size
                    except OSError:
                        total_bytes = 0
                    if total_bytes:
                        out['model_size_gb'] = round(total_bytes / 1_000_000_000, 2)
                        if cfg['device'] == 'cpu' and total_bytes > LARGE_CPU_MODEL_BYTES:
                            out['latency_warning'] = (
                                f"Configured CPU vision pair is {out['model_size_gb']} GB (>6 GB) and may exceed the "
                                f"{cfg['request_timeout_seconds']}s timeout on CPU. Use a compact 2B–4B VLM "
                                "(e.g., Qwen3-VL-2B-Instruct-Q4_K_M, Qwen3.5-2B, or Gemma-4-E2B) or a second GPU."
                            )
            else:
                out['reason'] = target.get('reason', UNAVAILABLE_GUIDANCE)
                out['setup_hint'] = UNAVAILABLE_GUIDANCE
            return out

    def inspect_bytes(self, data, question='', mode='describe', detail='', allow_blank=False, *,
                      cad_layout=None, request_generation=None):
        """Inspect raw image bytes with pixel stats + cached, warm-on-demand local VLM."""
        t_start = time.monotonic()
        generation = self.request_generation() if request_generation is None else request_generation
        if mode not in SYSTEM_PROMPTS:
            raise ValueError('mode must be describe, verify, ocr, or ui')
        if not isinstance(question, str) or len(question) > MAX_QUESTION_CHARS:
            raise ValueError(f'question must be at most {MAX_QUESTION_CHARS} characters')
        question = ' '.join(question.split())
        cfg = self._cfg()
        chosen_detail = detail or cfg['default_detail']
        if chosen_detail not in DETAIL_PROFILES:
            raise ValueError('detail must be fast, balanced, or high')

        stats = analyze_image_bytes(data)

        # Fast-path invisible/blank placeholders without CPU inference.
        if stats['is_fully_transparent'] and not allow_blank and not _wants_blank_inspection(question):
            return {
                'status': 'blank_placeholder',
                'visually_verified': True,
                'verified_by': 'deterministic_pixel_check',
                'observation': (
                    f"Fully transparent {stats['width']}x{stats['height']} {stats['format']} "
                    f"({stats['bytes']} bytes, 0 opaque pixels). Skipped neural vision model."
                ),
                'pixel_stats': stats,
                'cached': False,
                'cold_start': False,
                'load_ms': 0.0,
                'preprocess_ms': 0.0,
                'inference_ms': 0.0,
                'total_ms': round((time.monotonic() - t_start) * 1000, 2),
            }

        target = self._resolve_target(cfg)
        if not target.get('ready'):
            return {
                'status': 'vision_unavailable',
                'visually_verified': False,
                'verified_by': 'pixel_stats_only',
                'reason': target.get('reason', UNAVAILABLE_GUIDANCE),
                'setup_hint': UNAVAILABLE_GUIDANCE,
                'pixel_stats': stats,
                'cached': False,
                'cold_start': False,
                'total_ms': round((time.monotonic() - t_start) * 1000, 2),
            }

        managed = target['kind'] == 'llama_server'

        def error_result(reason):
            return {
                'status': 'vision_error',
                'visually_verified': False,
                'verified_by': 'pixel_stats_only',
                'reason': str(reason)[:220],
                'pixel_stats': stats,
                'cached': False,
                'total_ms': round((time.monotonic() - t_start) * 1000, 2),
            }

        # Normalize sentence-initial question words, preserving case in quoted identifiers and OCR.
        cache_question = question
        if mode in ('verify', 'describe'):
            cache_question = re.sub(r'^(What|Where|How|Which|Is|Are|Does|Do|Can) ', lambda m: m[0].lower(), question)
        system = SYSTEM_PROMPTS[mode]
        identity = count = aspect = None
        if cad_layout:
            # Supplied only by our own STL renderer. User files and web images
            # never provide system text, even if their PNG metadata names views.
            from cad_preview import panel_identity, hole_claim, aspect_claim
            identity = panel_identity(question, cad_layout)
            count = hole_claim(question, cad_layout)
            aspect = aspect_claim(question, cad_layout)
            if identity:
                # Identify the printed label independently. Neither the expected
                # label nor the proposed identity is passed to the image model.
                system = ('Transcribe the projection name printed at the top left of this CAD panel. '
                          'Reply with just one word: FRONT, RIGHT, TOP, ISOMETRIC or UNCERTAIN.')
            elif aspect:
                system = 'Compare the blue part silhouette in one CAD panel. Ignore labels and blank margins.'
            elif count:
                # Ask independently. Neither the claim nor the renderer count
                # should prime a small model to repeat the proposed number.
                system = 'Describe this single CAD projection. Answer in one short sentence.'
            else:
                panels = ', '.join(f'{place} = {label}' for place, label in cad_layout.items())
                system += (f' This is one part shown four times. Panel positions: {panels}. '
                           'Use these labels. Count features in a single relevant view. '
                           'Report the observed count only once. Compare it with the claim '
                           'before the final verdict. Different counts mean No.')
        cache_key = (stats['sha256'], mode, chosen_detail, cache_question, target['fingerprint'], system)
        with self._lock:
            if managed and generation != self._generation:
                return error_result('Vision request cancelled by unload')
            hit = self._cache.get(cache_key)
            if hit is not None:
                self._cache.move_to_end(cache_key)
                cached_out = dict(hit)
                cached_out.update(cached=True, cold_start=False, load_ms=0.0, preprocess_ms=0.0,
                                  inference_ms=0.0, total_ms=round((time.monotonic() - t_start) * 1000, 2))
                return cached_out

        # Preprocess image before acquiring the worker slot so encoding overlaps cleanly.
        if identity or count or aspect:
            from cad_preview import panel_crop
            data = panel_crop(data, (identity or count or aspect)['position'])
        encoded, mime, resized, preprocess_ms = preprocess_for_vision(data, chosen_detail)
        data_uri = f'data:{mime};base64,' + base64.b64encode(encoded).decode('ascii')
        prompt_text = question or {
            'describe': 'Describe what is visible in this image.',
            'verify': 'Summarize what is clearly visible in this image.',
            'ocr': 'Extract all clearly legible text from this image.',
            'ui': 'Inspect this UI screenshot for layout, readability, and visible issues.',
        }[mode]
        if identity:
            prompt_text = 'Read the printed view name. Omit the axes.'
        elif aspect:
            prompt_text = 'Is the blue part wider than tall or taller than wide? Reply only WIDER, TALLER or UNCERTAIN.'
        elif count:
            prompt_text = 'Count the pale circular holes in the blue part. Give the number in digits.'
        payload = {
            'model': target['model_label'],
            # Greedy decoding for repeatable CAD comparisons. Other image
            # tasks keep the worker's existing sampling behavior.
            'temperature': 0.0 if cad_layout else 0.05,
            'max_tokens': DETAIL_PROFILES[chosen_detail]['max_tokens'],
            'reasoning_format': 'none',
            'chat_template_kwargs': {'enable_thinking': False},
            'messages': [
                {'role': 'system', 'content': system},
                {'role': 'user', 'content': [
                    {'type': 'text', 'text': prompt_text},
                    {'type': 'image_url', 'image_url': {'url': data_uri}},
                ]},
            ],
        }

        # The Muse-Glimmer template defaults to xhigh even when enable_thinking is false.
        # Limit only the separate image worker, never the main assistant.
        if 'muse-glimmer' in target['model_label'].casefold():
            payload['reasoning_effort'] = 'low'
            payload['chat_template_kwargs']['reasoning_effort'] = 'low'

        with self._lock:
            if managed and generation != self._generation:
                return error_result('Vision request cancelled by unload')
            self._active_requests += 1
            if managed:
                self._managed_active_requests += 1
        try:
            attempt_error = None
            for attempt in range(2):
                host, port, base_path, api_key, cold_start, load_ms = self._ensure_worker(cfg, target, generation)
                with self._lock:
                    if managed and generation != self._generation:
                        raise RuntimeError('Vision request cancelled by unload')
                t_inf = time.monotonic()
                try:
                    status_code, raw_resp = self._http_json(
                        host, port, 'POST', base_path + '/v1/chat/completions',
                        body=payload, api_key=api_key, timeout=cfg['request_timeout_seconds'],
                    )
                    inference_ms = round((time.monotonic() - t_inf) * 1000, 1)
                    if status_code != 200:
                        err = RuntimeError(f'Vision worker HTTP {status_code}')
                        err._no_retry = 400 <= status_code < 500
                        raise err
                    body = json.loads(raw_resp.decode('utf8'))
                    choices = body.get('choices') or []
                    msg = choices[0].get('message', {}) if choices else {}
                    text = (msg.get('content') or '').strip()
                    if choices and choices[0].get('finish_reason') == 'length':
                        err = RuntimeError('Vision worker reached the token limit before completing the answer')
                        err._no_retry = True
                        raise err
                    # Some llama.cpp builds return raw recipient headers in content.
                    # Cache and forward only the final user-facing response.
                    if re.match(r'^(?:<\|start\|>assistant\s*)?to=\w+<\|message\|>', text):
                        text = text.rpartition('to=user<|message|>')[2] if 'to=user<|message|>' in text else ''
                        text = text.split('<|eot|>')[0].split('<|eom|>')[0].strip()
                    if text.startswith('<think>'):
                        text = text.partition('</think>')[2].strip()
                    if not text:
                        err = RuntimeError('Vision worker returned an empty response or no final answer')
                        err._no_retry = True
                        raise err
                    break
                except TimeoutError as exc:
                    # Restarting a slow model immediately repeats the whole timeout.
                    raise RuntimeError("Vision request timed out. Try fast detail, a smaller model or a longer timeout.") from exc
                except (OSError, http.client.HTTPException, RuntimeError) as exc:
                    attempt_error = exc
                    if target['kind'] == 'llama_server' and attempt == 0 and not getattr(exc, '_no_retry', False):
                        with self._lock:
                            if generation != self._generation:
                                raise RuntimeError('Vision request cancelled by unload')
                            # An older request must not kill a replacement worker.
                            if self._port == port and self._api_key == api_key:
                                if not self._cleanup_proc_locked():
                                    raise RuntimeError('Vision worker exit not confirmed; retry unload.')
                        continue
                    raise
            else:
                raise attempt_error
        except Exception as exc:
            with self._lock:
                if managed and generation != self._generation:
                    return error_result('Vision request cancelled by unload')
                self._last_error = str(exc)[:220]
            return error_result(exc)
        finally:
            with self._lock:
                self._active_requests = max(0, self._active_requests - 1)
                if managed and generation == self._generation:
                    self._managed_active_requests = max(0, self._managed_active_requests - 1)
                    self._last_used = time.monotonic()

        result = {
            'status': 'inspected',
            'visually_verified': True,
            'verified_by': 'local_vision_worker',
            'backend_model': 'local endpoint' if target['kind'] == 'endpoint' else target['model_label'],
            'device': cfg['device'],
            'mode': mode,
            'detail': chosen_detail,
            'resized_to': resized,
            'observation': text[:2000],
            'pixel_stats': stats,
            'cached': False,
            'cold_start': cold_start,
            'load_ms': load_ms,
            'preprocess_ms': preprocess_ms,
            'inference_ms': inference_ms,
            'total_ms': round((time.monotonic() - t_start) * 1000, 1),
            'provenance': PROVENANCE_NOTE,
        }
        if identity:
            label = text.strip().strip('*. ').casefold()
            result['panel_read'] = label if label in ('front', 'right', 'top', 'isometric') else None
            result['verdict'] = ('uncertain' if not result['panel_read'] else
                                 'match' if label == identity['claimed_view'] else 'mismatch')
        elif aspect:
            shape = text.strip().strip('*. ').casefold()
            result['model_shape'] = shape if shape in ('wider', 'taller') else None
            result['verdict'] = ('uncertain' if not result['model_shape'] else
                                 'match' if shape == aspect['claimed'] else 'mismatch')
        elif count:
            match = re.fullmatch(r'\s*(\d{1,4})[.]?\s*', text)
            found = int(match[1]) if match else None
            result['model_count'] = found
            result['verdict'] = ('uncertain' if found is None else
                                 'match' if found == count['claimed'] else 'mismatch')
        elif mode == 'verify':
            result['verdict'] = verification_verdict(text)
        with self._lock:
            if managed and generation != self._generation:
                # Unload fences publication as well as process startup.
                return error_result('Vision request cancelled by unload')
            self._cache[cache_key] = dict(result)
            self._cache.move_to_end(cache_key)
            while len(self._cache) > CACHE_CAPACITY:
                self._cache.popitem(last=False)
        return result


MANAGER = VisionManager()


def request_generation():
    return MANAGER.request_generation()


def prewarm_async(request_generation=None):
    return MANAGER.prewarm_async(request_generation=request_generation)


def inspect_bytes(data, question='', mode='describe', detail='', allow_blank=False, *,
                  cad_layout=None, request_generation=None):
    return MANAGER.inspect_bytes(data, question=question, mode=mode, detail=detail,
                                 allow_blank=allow_blank, cad_layout=cad_layout,
                                 request_generation=request_generation)


def register(w):
    @w.tool()
    def inspect_image(
        file: str = '',
        files: list[str] = [],
        question: str = '',
        mode: Literal['describe', 'verify', 'ocr', 'ui'] = 'describe',
        detail: Literal['fast', 'balanced', 'high', ''] = '',
        action: Literal['inspect', 'status', 'warm', 'unload'] = 'inspect',
    ) -> str:
        """Inspect 1–4 Inbox/Results images with pixel/blank checks and optional local CPU vision worker. Modes: describe, verify, ocr, ui. Detail: fast/balanced/high. Actions: inspect, status, warm, unload."""
        if action == 'status':
            return w.js(MANAGER.status())
        if action == 'unload':
            return w.js(MANAGER.unload())
        if action == 'warm':
            started = MANAGER.prewarm_async()
            return w.js(dict(warming=started, **MANAGER.status()))
        if action != 'inspect':
            raise w.Feedback('action must be inspect, status, warm, or unload')
        generation = MANAGER.request_generation()
        if file and files:
            raise w.Feedback('Provide either file or files, not both.')
        targets = [file] if file else list(files)
        if not targets or len(targets) > MAX_BATCH_FILES:
            raise w.Feedback(f'Provide 1 to {MAX_BATCH_FILES} image paths in Inbox or Results.')
        resolved = []
        for item in targets:
            if not isinstance(item, str) or not item.strip():
                raise w.Feedback('Each image path must be a non-empty Inbox or Results path.')
            resolved.append((item, w.locate(item, w.ASSETS)))
        results = []
        for label_path, real_path in resolved:
            entry = MANAGER.inspect_bytes(real_path.read_bytes(), question=question, mode=mode, detail=detail,
                                          request_generation=generation)
            results.append(dict(file=label_path, **entry))
        if len(results) == 1:
            return w.js(results[0])
        return w.js({
            'count': len(results),
            'visually_verified_count': sum(1 for item in results if item.get('visually_verified')),
            'results': results,
            'provenance': PROVENANCE_NOTE,
        })

    return inspect_image


def _interactive_configure():
    cfg = load_settings()
    print('Current Glimmer Workshop Vision settings:')
    print(json.dumps(MANAGER.status(), indent=2))
    print('\nPress Enter to keep any existing value. Local paths stay on this PC only.')
    enabled = input(f"Enabled [auto/on/off] ({cfg['enabled']}): ").strip().lower()
    if enabled:
        cfg['enabled'] = enabled
    device = input(f"Device [cpu/gpu] ({cfg['device']}): ").strip().lower()
    if device:
        cfg['device'] = device
    if cfg['device'] == 'gpu':
        gpu_dev = input(f"Optional llama.cpp --device ID for 2nd GPU ({cfg['gpu_device'] or 'none'}): ").strip()
        if gpu_dev:
            cfg['gpu_device'] = '' if gpu_dev.lower() == 'none' else gpu_dev
    model = input(f"Vision GGUF path ({cfg['model_path'] or 'auto-discover Models/Vision'}): ").strip().strip('"')
    if model:
        cfg['model_path'] = '' if model.lower() == 'auto' else model
    mmproj = input(f"Matching mmproj GGUF path ({cfg['mmproj_path'] or 'auto-discover Models/Vision'}): ").strip().strip('"')
    if mmproj:
        cfg['mmproj_path'] = '' if mmproj.lower() == 'auto' else mmproj
    ttl = input(f"Idle auto-unload seconds, 0=never ({cfg['idle_ttl_seconds']}): ").strip()
    if ttl:
        cfg['idle_ttl_seconds'] = int(ttl)
    detail = input(f"Default detail [fast/balanced/high] ({cfg['default_detail']}): ").strip().lower()
    if detail:
        cfg['default_detail'] = detail
    save_settings(cfg)
    print('\nSaved Vision settings.json. Updated status:')
    print(json.dumps(MANAGER.status(), indent=2))


def main():
    parser = argparse.ArgumentParser(description='Manage and benchmark Glimmer Workshop on-demand local vision.')
    parser.add_argument('--status', action='store_true', help='Print current vision worker status and discovery.')
    parser.add_argument('--interactive', action='store_true', help='Interactively edit Vision settings.json.')
    parser.add_argument('--warm', action='store_true', help='Pre-warm the vision worker.')
    parser.add_argument('--unload', action='store_true', help='Unload any running vision worker.')
    parser.add_argument('--test', metavar='IMAGE', help='Inspect a local image file once.')
    parser.add_argument('--benchmark', metavar='IMAGE', help='Measure cold, warm, and cached latency on a local image.')
    parser.add_argument('--question', default='Describe what is clearly visible.', help='Question for --test or --benchmark.')
    parser.add_argument('--mode', choices=tuple(SYSTEM_PROMPTS), default='describe')
    parser.add_argument('--detail', choices=tuple(DETAIL_PROFILES), default='')
    args = parser.parse_args()

    if args.interactive:
        _interactive_configure()
        return
    if args.unload:
        print(json.dumps(MANAGER.unload(), indent=2))
        return
    if args.warm:
        MANAGER.prewarm_async()
        time.sleep(0.2)
        print(json.dumps(MANAGER.status(), indent=2))
        return
    if args.test:
        data = Path(args.test).read_bytes()
        print(json.dumps(MANAGER.inspect_bytes(data, question=args.question, mode=args.mode, detail=args.detail), indent=2))
        return
    if args.benchmark:
        data = Path(args.benchmark).read_bytes()
        MANAGER.unload()
        MANAGER.clear_cache()
        cold = MANAGER.inspect_bytes(data, question=args.question, mode=args.mode, detail=args.detail)
        MANAGER.clear_cache()
        warm, cached = {}, {}
        if cold['status'] == 'inspected':
            warm = MANAGER.inspect_bytes(data, question=args.question, mode=args.mode, detail=args.detail)
        if warm.get('status') == 'inspected':
            cached = MANAGER.inspect_bytes(data, question=args.question, mode=args.mode, detail=args.detail)
        summary = {
            'status': cold['status'],
            'model': cold.get('backend_model'),
            'detail': cold.get('detail', args.detail or MANAGER._cfg()['default_detail']),
            'warm_status': warm.get('status'),
            'cached_status': cached.get('status'),
            'cache_hit': cached.get('cached', False),
            'cold_total_ms': cold.get('total_ms'),
            'cold_load_ms': cold.get('load_ms'),
            'cold_inference_ms': cold.get('inference_ms'),
            'warm_total_ms': warm.get('total_ms'),
            'warm_inference_ms': warm.get('inference_ms'),
            'cached_total_ms': cached.get('total_ms') if cached.get('cached') else None,
            'observation': cold.get('observation', cold.get('reason')),
        }
        print(json.dumps(summary, indent=2))
        MANAGER.unload()
        return
    print(json.dumps(MANAGER.status(), indent=2))


if __name__ == '__main__':
    main()
