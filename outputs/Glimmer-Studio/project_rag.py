"""Local, reversible, hash-verified Hybrid RAG for Glimmer Workshop.

Combines structural code/document chunking, SQLite FTS5 BM25 lexical search,
identifier-aware subword cosine retrieval, optional zero-VRAM CPU local neural
embeddings (via llama-server --embedding or a loopback /v1/embeddings server),
Reciprocal Rank Fusion (RRF), and static dependency augmentation.

Zero background daemon, zero main-GPU VRAM impact by default, strict cross-project
isolation, and automatic SHA-256 staleness verification on every query.
"""
import argparse
import array
import ast
import atexit
from collections import Counter, defaultdict
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from typing import Literal

D = Path(__file__).resolve().parent
if str(D) not in sys.path:
    sys.path.insert(0, str(D))

import project_files as pf
import code_sections
import code_calls

ROOT = D.parent.parent
SETTINGS_PATH = D / 'RAG settings.json'
EMBED_MODELS_DIR = ROOT / 'Models' / 'Embeddings'
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

MAX_INDEX_FILES = 1500
MAX_INDEX_BYTES = 20_000_000
MAX_DOC_BYTES = 32_000_000
MAX_QUERY_CHARS = 300
MAX_RESULTS = 15
RRF_K = 30.0
INDEX_LOCK = threading.RLock()

DEFAULT_SETTINGS = {
    'mode': 'auto',
    'backend': 'llama_server',
    'llama_server_path': '',
    'embedding_model_path': '',
    'query_prefix': '',
    'document_prefix': '',
    'endpoint_url': '',
    'device': 'cpu',
    'gpu_device': '',
    'gpu_layers': 0,
    'threads': 0,
    'idle_ttl_seconds': 300,
    'request_timeout_seconds': 30,
    'startup_timeout_seconds': 30,
}

STOPWORDS = frozenset(
    'the and for with from that this into your have has are was were been will '
    'would could should what where when how why who which about does did not but '
    'use used using file files code line lines'.split()
)


def load_settings(path=None):
    target = Path(path) if path else SETTINGS_PATH
    cfg = dict(DEFAULT_SETTINGS)
    if target.is_file():
        raw = json.loads(target.read_bytes())
        if not isinstance(raw, dict):
            raise ValueError('RAG settings must be a JSON object')
        for key in DEFAULT_SETTINGS:
            if key in raw:
                cfg[key] = raw[key]
    validate_settings(cfg)
    return cfg


def validate_settings(cfg):
    import vision_worker as vw
    if cfg['mode'] not in ('auto', 'hybrid', 'lexical'):
        raise ValueError('mode must be auto, hybrid, or lexical')
    if cfg['backend'] not in ('llama_server', 'openai_loopback'):
        raise ValueError('backend must be llama_server or openai_loopback')
    if cfg['device'] not in ('cpu', 'gpu'):
        raise ValueError('device must be cpu or gpu')
    for key in ('llama_server_path', 'embedding_model_path', 'endpoint_url', 'gpu_device', 'query_prefix', 'document_prefix'):
        if not isinstance(cfg[key], str) or len(cfg[key]) > 512:
            raise ValueError(f'Invalid string setting: {key}')
    if cfg['endpoint_url']:
        vw.parse_loopback_endpoint(cfg['endpoint_url'])
    for key, low, high in (
        ('gpu_layers', 0, 999),
        ('threads', 0, 128),
        ('idle_ttl_seconds', 0, 3600),
        ('request_timeout_seconds', 5, 180),
        ('startup_timeout_seconds', 5, 120),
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


def expand_identifiers(text):
    """Split camelCase, PascalCase, snake_case and kebab-case tokens for better code recall."""
    # Insert spaces at camelCase boundaries while keeping the original text intact.
    split_camel = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', text)
    split_acro = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1 \2', split_camel)
    split_sep = re.sub(r'[_./\\:-]+', ' ', split_acro)
    return text + '\n' + split_sep


def word_tokens(text):
    expanded = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', text)
    expanded = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1 \2', expanded)
    raw = re.findall(r'[a-z0-9]+(?:\.[0-9]+)?', expanded.casefold())
    return [t for t in raw if (len(t) > 1 or t.isdigit()) and t not in STOPWORDS]


def subword_features(text):
    """Build weighted identifier + character-trigram features for zero-dependency semantic/typo recall."""
    counts = Counter()
    words = word_tokens(text)
    for tok in words:
        counts['w:' + tok] += 2.0
        if len(tok) >= 4:
            counts['p:' + tok[:4]] += 1.0
            padded = f'^{tok}$'
            for i in range(len(padded) - 2):
                counts['g:' + padded[i:i + 3]] += 0.45
    return counts


def _chunk_window(lines, start_line, end_line, symbol, max_lines=50, overlap=8):
    out = []
    if end_line < start_line:
        return out
    cur = start_line
    while cur <= end_line:
        stop = min(end_line, cur + max_lines - 1)
        body = '\n'.join(lines[cur - 1:stop]).strip('\n')
        if body.strip():
            out.append((cur, stop, symbol, body))
        if stop >= end_line:
            break
        cur = max(cur + 1, stop - overlap + 1)
    return out


def chunk_document(rel_path, text, source_kind='code'):
    """Split code, markdown, office docs, handoffs, or memory into cited structural chunks."""
    lines = pf.lines(text)
    if not lines:
        return []
    ext = Path(rel_path).suffix.lower()

    if source_kind == 'document':
        # Group document_text.py output by Page N / Sheet name / paragraph blocks.
        chunks = []
        group_label = ''
        group_start = 1
        buf_lines = []
        for idx, line in enumerate(lines, 1):
            m = re.match(r'^((?:Page \d+|Workbook|[^:]{1,40} row \d+|Paragraph \d+)):\s*', line)
            label = m.group(1) if m else ''
            # Collapse sheet rows by sheet name so one sheet forms clean windows instead of 1-line chunks.
            if ' row ' in label:
                label = label.rsplit(' row ', 1)[0]
            elif label.startswith('Paragraph '):
                label = 'Paragraphs'
            if buf_lines and ((label and group_label and label != group_label) or len(buf_lines) >= 28):
                chunks.append((group_start, idx - 1, group_label or 'document', '\n'.join(buf_lines)))
                group_start = idx
                buf_lines = []
            if not buf_lines:
                group_start = idx
                group_label = label or 'document'
            buf_lines.append(line)
        if buf_lines:
            chunks.append((group_start, len(lines), group_label or 'document', '\n'.join(buf_lines)))
        return chunks

    if ext == '.py' and source_kind == 'code':
        try:
            tree = ast.parse(text)
            spans = []
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    spans.append((node.lineno, getattr(node, 'end_lineno', node.lineno), node.name))
                elif isinstance(node, ast.ClassDef):
                    methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    if methods and (getattr(node, 'end_lineno', node.lineno) - node.lineno) > 55:
                        first_m = methods[0].lineno
                        if first_m > node.lineno:
                            spans.append((node.lineno, first_m - 1, node.name))
                        for m_node in methods:
                            spans.append((m_node.lineno, getattr(m_node, 'end_lineno', m_node.lineno), f'{node.name}.{m_node.name}'))
                    else:
                        spans.append((node.lineno, getattr(node, 'end_lineno', node.lineno), node.name))
            if spans:
                spans.sort()
                chunks = []
                cursor = 1
                for s_start, s_end, sym in spans:
                    if s_start > cursor:
                        chunks.extend(_chunk_window(lines, cursor, s_start - 1, 'module', 45, 6))
                    chunks.extend(_chunk_window(lines, s_start, s_end, sym, 55, 8))
                    cursor = max(cursor, s_end + 1)
                if cursor <= len(lines):
                    chunks.extend(_chunk_window(lines, cursor, len(lines), 'module', 45, 6))
                if chunks:
                    return chunks
        except (SyntaxError, ValueError, RecursionError):
            pass

    if ext in code_sections.LANGUAGES or ext in ('.scad','.css'):
        if ext in code_sections.LANGUAGES:
            marks = code_sections.marks(ext, '\n'.join(lines))
        else:
            decl = re.compile(r'^\s*(@media[^{]+|[.#]?[A-Za-z_][\w-]*\s*\{)')
            marks = [(i, m[1].strip()[:60]) for i, line in enumerate(lines, 1) if (m := decl.match(line))]
        if marks:
            chunks = []
            if marks[0][0] > 1:
                chunks.extend(_chunk_window(lines, 1, marks[0][0] - 1, 'top', 45, 6))
            for pos, (start_ln, sym) in enumerate(marks):
                end_ln = (marks[pos + 1][0] - 1) if pos + 1 < len(marks) else len(lines)
                chunks.extend(_chunk_window(lines, start_ln, end_ln, sym, 55, 8))
            if chunks:
                return chunks

    if ext in ('.md', '.txt', '.html') or source_kind in ('notes', 'handoff'):
        heading_re = re.compile(r'^(?:#{1,4}\s+(.+)|<h[1-3][^>]*>([^<]+)</h[1-3]>)', re.I)
        sections = []
        for idx, line in enumerate(lines, 1):
            m = heading_re.match(line.strip())
            if m:
                title = (m.group(1) or m.group(2) or '').strip()[:70]
                if title:
                    sections.append((idx, title))
        if sections:
            chunks = []
            if sections[0][0] > 1:
                chunks.extend(_chunk_window(lines, 1, sections[0][0] - 1, 'preamble', 45, 6))
            for pos, (start_ln, title) in enumerate(sections):
                end_ln = (sections[pos + 1][0] - 1) if pos + 1 < len(sections) else len(lines)
                chunks.extend(_chunk_window(lines, start_ln, end_ln, title, 45, 8))
            if chunks:
                return chunks

    return _chunk_window(lines, 1, len(lines), Path(rel_path).stem, 45, 8)


def _pack_vector(vec):
    norm = math.sqrt(sum(v * v for v in vec))
    if not math.isfinite(norm) or norm <= 1e-12:
        return b''
    arr = array.array('f', (v / norm for v in vec))
    return arr.tobytes()


def _unpack_vector(blob):
    arr = array.array('f')
    arr.frombytes(blob)
    return arr


def _dot(a, b):
    if len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


class EmbeddingManager:
    """Optional warm-on-demand loopback embedding worker (CPU-only 0 MiB VRAM by default)."""

    def __init__(self, settings_path=None, models_dir=None):
        self.settings_path = Path(settings_path) if settings_path else SETTINGS_PATH
        self.models_dir = Path(models_dir) if models_dir else EMBED_MODELS_DIR
        self._lock = threading.RLock()
        self._proc = None
        self._port = None
        self._api_key = None
        self._fingerprint = None
        self._model_label = ''
        self._ready_event = None
        self._start_error = ''
        self._last_used = 0.0
        self._active = 0
        self._stop_failed = False
        self._generation = 0
        self._last_error = ''
        self._watchdog_started = False
        atexit.register(self.unload)

    def _cfg(self):
        return load_settings(self.settings_path)

    def discover_model(self, cfg):
        explicit = cfg.get('embedding_model_path', '').strip()
        if explicit:
            p = Path(explicit).expanduser()
            return p if p.is_file() else None
        if not self.models_dir.is_dir():
            return None
        ggufs = sorted(p for p in self.models_dir.glob('*.gguf') if p.is_file() and not p.is_symlink())
        return ggufs[0] if ggufs else None

    def resolve_target(self, cfg=None):
        import vision_worker as vw
        cfg = cfg or self._cfg()
        if cfg['mode'] == 'lexical':
            return dict(ready=False, state='lexical_only', reason='RAG mode set to lexical.')
        if cfg['backend'] == 'openai_loopback' or cfg['endpoint_url']:
            if not cfg['endpoint_url']:
                return dict(ready=False, state='unconfigured', reason='endpoint_url is empty.')
            host, port, base_path = vw.parse_loopback_endpoint(cfg['endpoint_url'])
            return dict(ready=True, kind='endpoint', host=host, port=port, base_path=base_path,
                        fingerprint=f'embed_ep:{host}:{port}{base_path}', model_label=cfg['endpoint_url'])
        binary = vw.find_llama_server(cfg)
        model = self.discover_model(cfg)
        if not binary or not model:
            return dict(ready=False, state='subword_fallback',
                        reason='No local embedding GGUF configured; using fast zero-VRAM BM25 + subword hybrid.')
        t_dec, _ = vw.default_threads()
        threads = cfg['threads'] or t_dec
        fp = '|'.join((vw.file_identity(binary), vw.file_identity(model), cfg['device'], cfg['gpu_device'], str(cfg['gpu_layers']), str(threads)))
        return dict(ready=True, kind='llama_server', binary=binary, model=model, device=cfg['device'],
                    gpu_device=cfg['gpu_device'], gpu_layers=cfg['gpu_layers'], threads=threads,
                    fingerprint=fp, model_label=model.name)

    def _build_command(self, target, port):
        # Omit --pooling so llama-server uses each GGUF's native pooling (cls for BGE, mean for Nomic, last for Qwen3).
        cmd = [
            str(target['binary']),
            '--model', str(target['model']),
            '--embedding',
            '--host', '127.0.0.1',
            '--port', str(port),
            '-c', '2048',
            '-b', '2048',
            '-ub', '2048',
            '-np', '1',
            '-t', str(target['threads']),
            '--no-warmup',
        ]
        if target['device'] == 'cpu':
            cmd.extend(['-ngl', '0'])
        else:
            ngl = target['gpu_layers'] if target['gpu_layers'] > 0 else 99
            cmd.extend(['-ngl', str(ngl)])
            if target['gpu_device']:
                cmd.extend(['--device', target['gpu_device']])
        return cmd

    def _cleanup_locked(self):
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
                self._last_error = 'Embedding worker exit not confirmed; will retry cleanup.'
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

    def unload(self):
        with self._lock:
            self._generation += 1
            was_running = self._proc is not None and self._proc.poll() is None
            confirmed = self._cleanup_locked()
            return dict(unloaded=was_running and confirmed, worker_state='stopped' if confirmed else 'stop_unconfirmed')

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
                        self._cleanup_locked()
                        continue
                    if self._ready_event is not None and not self._ready_event.is_set():
                        continue
                    try:
                        ttl = self._cfg()['idle_ttl_seconds']
                    except Exception:
                        ttl = DEFAULT_SETTINGS['idle_ttl_seconds']
                    if ttl > 0 and self._active == 0 and (time.monotonic() - self._last_used) >= ttl:
                        self._cleanup_locked()

        threading.Thread(target=loop, name='glimmer-rag-embed-watchdog', daemon=True).start()

    def _http_json(self, host, port, method, path, body=None, api_key=None, timeout=20):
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
            raw = resp.read(4_000_000)
            return resp.status, raw
        finally:
            conn.close()

    def _ensure_worker(self, cfg, target, generation=None):
        if target['kind'] == 'endpoint':
            return target['host'], target['port'], target['base_path'], None
        wait_event = None
        with self._lock:
            if generation is not None and generation != self._generation:
                raise RuntimeError('Embedding worker was unloaded')
            if not self._stop_failed and self._proc is not None and self._proc.poll() is None and self._fingerprint == target['fingerprint']:
                if self._ready_event is None or self._ready_event.is_set():
                    self._last_used = time.monotonic()
                    return '127.0.0.1', self._port, '', self._api_key
                wait_event = self._ready_event
            else:
                if not self._cleanup_locked():
                    raise RuntimeError(self._last_error)
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('127.0.0.1', 0))
                    port = s.getsockname()[1]
                api_key = secrets.token_hex(24)
                cmd = self._build_command(target, port)
                env = {k: v for k, v in os.environ.items()
                       if k.upper() in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'USERPROFILE',
                                        'HOME', 'LOCALAPPDATA', 'APPDATA', 'CUDA_PATH', 'LD_LIBRARY_PATH')}
                if target['device'] == 'cpu':
                    env['CUDA_VISIBLE_DEVICES'] = '-1'
                env['LLAMA_API_KEY'] = api_key
                ready_ev = threading.Event()
                proc = subprocess.Popen(
                    cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    cwd=target['binary'].parent, env=env, creationflags=NO_WINDOW,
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
                raise RuntimeError('Timed out waiting for warming embedding worker')
            with self._lock:
                if self._stop_failed or self._ready_event is not wait_event or self._start_error or self._proc is None or self._proc.poll() is not None:
                    raise RuntimeError(self._start_error or 'Warming embedding worker failed to start')
                self._last_used = time.monotonic()
                return '127.0.0.1', self._port, '', self._api_key

        deadline = time.monotonic() + cfg['startup_timeout_seconds']
        delay = 0.05
        try:
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f'Embedding worker exited during startup (code {proc.returncode})')
                try:
                    status, _ = self._http_json('127.0.0.1', port, 'GET', '/health', api_key=api_key, timeout=1.5)
                    if status == 200:
                        with self._lock:
                            if self._proc is not proc or self._stop_failed:
                                ready_ev.set()
                                raise RuntimeError('Embedding worker was unloaded during startup')
                            self._last_used = time.monotonic()
                            self._start_error = ''
                            ready_ev.set()
                        return '127.0.0.1', port, '', api_key
                except OSError:
                    pass
                time.sleep(delay)
                delay = min(0.15, delay * 1.4)
            raise RuntimeError('Embedding worker timed out waiting for readiness')
        except Exception as exc:
            with self._lock:
                msg = str(exc)[:200]
                self._last_error = msg
                self._start_error = msg
                if self._proc is proc:
                    self._cleanup_locked()
                else:
                    ready_ev.set()
            raise

    def embed_texts(self, texts, cfg=None, target=None):
        """Return list of normalized float32 byte blobs for texts, or None if unavailable."""
        if not texts:
            return []
        cfg = cfg or self._cfg()
        target = target or self.resolve_target(cfg)
        if not target.get('ready'):
            return None
        with self._lock:
            self._active += 1
            generation = self._generation
        try:
            host, port, base_path, api_key = self._ensure_worker(cfg, target, generation)
            blobs = []
            for start in range(0, len(texts), 16):
                batch = [t[:1500] for t in texts[start:start + 16]]
                status, raw = self._http_json(
                    host, port, 'POST', base_path + '/v1/embeddings',
                    body={'model': target['model_label'], 'input': batch},
                    api_key=api_key, timeout=cfg['request_timeout_seconds'],
                )
                if status != 200:
                    raise RuntimeError(f'Embedding HTTP {status}')
                data = json.loads(raw.decode('utf8')).get('data') or []
                data.sort(key=lambda row: row.get('index', 0))
                if (len(data) != len(batch) or
                        [row.get('index', i) for i, row in enumerate(data)] != list(range(len(batch)))):
                    raise RuntimeError('Embedding count mismatch')
                for row in data:
                    blobs.append(_pack_vector(row['embedding']))
            with self._lock:
                if generation != self._generation:
                    raise RuntimeError('Embedding request cancelled by unload')
            return blobs
        except Exception as exc:
            with self._lock:
                self._last_error = str(exc)[:200]
            return None
        finally:
            with self._lock:
                self._active = max(0, self._active - 1)
                self._last_used = time.monotonic()

    def status(self):
        cfg = self._cfg()
        target = self.resolve_target(cfg)
        with self._lock:
            alive = self._proc is not None and self._proc.poll() is None
            return {
                'mode': cfg['mode'],
                'neural_configured': bool(target.get('ready')),
                'neural_state': 'stop_unconfirmed' if self._stop_failed else 'warm' if alive else ('ready' if target.get('ready') else target.get('state')),
                'model': 'local endpoint' if target.get('kind') == 'endpoint' else target.get('model_label', ''),
                'device': cfg['device'],
                'models_dir': str(self.models_dir),
                'last_error': self._last_error or None,
            }


EMBEDDER = EmbeddingManager()


def _index_dir(w):
    folder = w.OUT.parent / 'Index'
    if folder.exists() or folder.is_symlink():
        w.owned(folder)
    return folder


def _scope_db_path(w, scope_key):
    folder = _index_dir(w)
    folder.mkdir(exist_ok=True)
    w.owned(folder)
    p = folder / (hashlib.sha256(scope_key.encode('utf8')).hexdigest()[:32] + '.sqlite3')
    for suffix in ('', '-wal', '-shm', '-journal'):
        item = Path(str(p) + suffix)
        if item.exists() or item.is_symlink():
            w.check(item.is_file() and not item.is_symlink() and item.resolve() == item and item.stat().st_nlink == 1, 'Invalid index file')
    return p


def _init_db(conn):
    conn.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=NORMAL;
        CREATE TABLE IF NOT EXISTS sources (
            rel_path TEXT PRIMARY KEY,
            source_kind TEXT NOT NULL,
            mtime_ns INTEGER NOT NULL,
            size INTEGER NOT NULL,
            content_sha256 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rel_path TEXT NOT NULL,
            source_kind TEXT NOT NULL,
            symbol TEXT NOT NULL,
            line_start INTEGER NOT NULL,
            line_end INTEGER NOT NULL,
            content TEXT NOT NULL,
            search_text TEXT NOT NULL,
            content_sha256 TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_chunks_path ON chunks(rel_path);
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            symbol, rel_path, search_text,
            content='chunks', content_rowid='id',
            tokenize='porter unicode61'
        );
        CREATE TABLE IF NOT EXISTS embeddings (
            content_sha256 TEXT NOT NULL,
            model_fp TEXT NOT NULL,
            vec BLOB NOT NULL,
            PRIMARY KEY (content_sha256, model_fp)
        );
    """)


def _extract_doc_text(w, path):
    proc = subprocess.run(
        [sys.executable, '-I', '-B', str(Path(__file__).with_name('document_text.py')), path.suffix.lower()],
        input=path.read_bytes(), capture_output=True, timeout=24, creationflags=NO_WINDOW,
    )
    w.check(proc.returncode == 0, 'Document extraction failed')
    return w.redact(proc.stdout.decode('utf8'))


def _collect_sources(w, folder='', project='', include_docs=True, include_memory=True):
    """Collect eligible project sources while enforcing every Workshop security boundary."""
    sources = {}  # rel_path -> dict(kind, mtime_ns, size, sha256, text_loader, text_if_loaded)
    text_files_for_links = {}
    asset_names = set()
    omitted = []

    resolved_folder = folder.strip().rstrip('/\\')
    resolved_project = project.strip()
    if resolved_folder:
        comps = w.parts(w.read_scope(resolved_folder))
        w.check(len(comps) >= 2 and comps[0] in ('Inbox', 'Results'), 'Choose one subfolder such as Inbox/RateDemo or Results/Code-...')
        resolved_folder = '/'.join(comps)
        base = w.owned(w.BOX if comps[0] == 'Inbox' else w.OUT)
        if comps[0] == 'Results':
            w.check(len(comps) == 2 and re.fullmatch('Code-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}', comps[1]), 'Select a staged Code folder')
        for item in comps[1:]:
            base = w.owned(base / item)
        inferred, _ = w.identity(resolved_folder, '')
        if inferred and resolved_project and inferred.casefold() != resolved_project.casefold():
            raise w.Feedback('Folder and project refer to different projects. Use the matching name or search each separately.')
        resolved_project = resolved_project or inferred
    else:
        w.check(bool(resolved_project), 'Supply folder or project')
        w.clean(resolved_project)
        inbox_dir = w.BOX / resolved_project
        if inbox_dir.is_dir() and not inbox_dir.is_symlink() and not inbox_dir.is_junction():
            base = w.owned(inbox_dir)
            resolved_folder = w.rel(base)
        else:
            base = None

    total_bytes = 0
    doc_bytes = 0
    if base is not None:
        visited = 0

        def scan(directory,rules=()):
            if not resolved_folder.startswith("Results/"):rules=rules+((directory,pf.ignore_rules(directory)),)
            nonlocal visited, total_bytes, doc_bytes
            for p in sorted(directory.iterdir(), key=lambda x: x.name.lower()):
                visited += 1
                if visited > 6000 or len(sources) >= MAX_INDEX_FILES:
                    omitted.append('index file cap reached')
                    return
                rel_local = p.relative_to(base).as_posix()
                if resolved_folder.startswith('Results/') and rel_local in ('changes.diff', 'verification.json', w.TRACK, w.BASE):
                    continue
                if p.is_symlink() or p.is_junction():
                    omitted.append('linked item excluded')
                    continue
                if p.name.startswith('.') and p.name.lower() not in pf.DOT_NAMES:
                    omitted.append('hidden item excluded')
                    continue
                if p.name.lower() in w.IGNORED:
                    omitted.append(rel_local+' (dependency or cache)')
                    continue
                reason = pf.generated_skip(p,rules,w.CODE,w.BARE) if rules else ''
                if reason:
                    omitted.append(f'{rel_local} ({reason}, search that folder directly to include it)')
                    continue
                try:
                    w.filename(p.name)
                except w.SensitiveName:
                    omitted.append('sensitive item excluded')
                    continue
                except ValueError:
                    omitted.append('invalid name excluded')
                    continue
                if p.is_dir():
                    scan(w.owned(p),rules)
                    continue
                ext = p.suffix.lower()
                if p.name.lower() in w.RESERVED:
                    omitted.append(rel_local)
                    continue
                if ext in w.ASSETS:
                    asset_names.add(rel_local)
                    continue
                if w.typed(p, w.TEXT):
                    try:
                        rp = w.regular_file(p, w.TEXT)
                        st = rp.stat()
                        if total_bytes + st.st_size > MAX_INDEX_BYTES:
                            omitted.append('size budget reached')
                            continue
                        raw_bytes = rp.read_bytes()
                        text = w.redact(pf.normalized(raw_bytes), p.suffix)
                    except (ValueError, OSError, UnicodeError):
                        omitted.append('unreadable or sensitive item excluded')
                        continue
                    total_bytes += len(raw_bytes)
                    display_path = resolved_folder + '/' + rel_local
                    kind = 'notes' if p.name.upper() in ('WORKSHOP.MD','AGENTS.MD','CLAUDE.MD','HANDOFF.MD') else 'code'
                    sources[display_path] = {
                        'kind': kind,
                        'mtime_ns': st.st_mtime_ns,
                        'size': st.st_size,
                        'sha256': hashlib.sha256(text.encode('utf8')).hexdigest(),
                        'text': text,
                        'rel_local': rel_local,
                    }
                    text_files_for_links[rel_local] = text
                elif include_docs and ext in w.DOCS:
                    try:
                        rp = w.regular_file(p, w.DOCS)
                        st = rp.stat()
                        if doc_bytes + st.st_size > MAX_DOC_BYTES:
                            omitted.append('document size budget reached')
                            continue
                        raw_bytes = rp.read_bytes()
                        file_sha = hashlib.sha256(raw_bytes).hexdigest()
                    except (ValueError, OSError):
                        omitted.append('unreadable document excluded')
                        continue
                    doc_bytes += len(raw_bytes)
                    display_path = resolved_folder + '/' + rel_local
                    sources[display_path] = {
                        'kind': 'document',
                        'mtime_ns': st.st_mtime_ns,
                        'size': st.st_size,
                        'sha256': file_sha,
                        'doc_path': rp,
                        'rel_local': rel_local,
                    }
                else:
                    omitted.append(rel_local)

        scan(base)

    # Scoped project handoffs and explicit project memory (strictly isolated to exact project name).
    if include_memory and resolved_project:
        try:
            for note_rel, note_text in w.saved_notes(resolved_project):
                sources[note_rel] = {
                    'kind': 'handoff',
                    'mtime_ns': 0,
                    'size': len(note_text.encode('utf8')),
                    'sha256': hashlib.sha256(note_text.encode('utf8')).hexdigest(),
                    'text': note_text,
                    'rel_local': note_rel,
                }
        except (ValueError, OSError):
            pass
        try:
            mem_data = w.memory.load(w, resolved_project)
            if mem_data.get('notes'):
                lines = [f"{row['key']}: {row['value']}" for row in sorted(mem_data['notes'].values(), key=lambda x: x['key'])]
                mem_text = w.screen('\n'.join(lines))
                mem_key = f'project_memory:{resolved_project}'
                sources[mem_key] = {
                    'kind': 'memory',
                    'mtime_ns': 0,
                    'size': len(mem_text.encode('utf8')),
                    'sha256': hashlib.sha256(mem_text.encode('utf8')).hexdigest(),
                    'text': mem_text,
                    'rel_local': mem_key,
                }
        except (ValueError, OSError, KeyError):
            pass

    scope_key = f'folder={resolved_folder.casefold()}|project={resolved_project.casefold()}'
    return scope_key, resolved_folder, resolved_project, sources, text_files_for_links, asset_names, omitted


def _sync_index(w, conn, sources, managed_kinds=None):
    """Incrementally sync SQLite index using SHA-256 verification. Never retains stale chunks."""
    existing = {
        row[0]: (row[1], row[2], row[3], row[4])
        for row in conn.execute('SELECT rel_path, source_kind, mtime_ns, size, content_sha256 FROM sources')
    }
    # Re-split unchanged files once after an upgrade or grammar change.
    parser_key = 'sections-v2:' + ','.join(
        lang for lang in sorted(set(code_sections.LANGUAGES.values())) if code_sections.grammar(lang) is not None)
    conn.execute('CREATE TABLE IF NOT EXISTS section_format (version TEXT PRIMARY KEY)')
    if not conn.execute('SELECT 1 FROM section_format WHERE version=?', (parser_key,)).fetchone():
        with conn:
            conn.execute("UPDATE sources SET content_sha256=''")
            conn.execute('DELETE FROM section_format')
            conn.execute('INSERT INTO section_format VALUES (?)', (parser_key,))
        existing = {path:(*meta[:3],'') for path,meta in existing.items()}
    # Only purge paths whose source_kind is actively managed in this call (preserves cached PDFs/memory when toggled off).
    removed = [
        path for path, meta in existing.items()
        if path not in sources and (managed_kinds is None or meta[0] in managed_kinds)
    ]
    reindexed = 0
    doc_errors = 0

    with conn:
        def purge_path(target_path):
            old_rows = conn.execute(
                'SELECT id, symbol, rel_path, search_text FROM chunks WHERE rel_path=?',
                (target_path,),
            ).fetchall()
            for cid, sym, rp, stxt in old_rows:
                conn.execute(
                    "INSERT INTO chunks_fts(chunks_fts, rowid, symbol, rel_path, search_text) VALUES('delete', ?, ?, ?, ?)",
                    (cid, sym, rp, stxt),
                )
            conn.execute('DELETE FROM chunks WHERE rel_path=?', (target_path,))

        for path in removed:
            purge_path(path)
            conn.execute('DELETE FROM sources WHERE rel_path=?', (path,))

        for path, info in sources.items():
            prev = existing.get(path)
            if prev and prev[0] == info['kind'] and prev[3] == info['sha256']:
                continue
            # Load document text lazily only when the binary file's SHA-256 is new or changed!
            if 'text' in info:
                text = info['text']
            else:
                try:
                    text = _extract_doc_text(w, info['doc_path'])
                except (ValueError, OSError, subprocess.SubprocessError):
                    if prev:
                        purge_path(path)
                        conn.execute('DELETE FROM sources WHERE rel_path=?', (path,))
                    doc_errors += 1
                    continue

            if prev:
                purge_path(path)

            chunks = chunk_document(path, text, info['kind'])
            for line_start, line_end, symbol, body in chunks:
                stext = expand_identifiers(f'{symbol}\n{body}')
                csha = hashlib.sha256(body.encode('utf8')).hexdigest()
                cur = conn.execute(
                    'INSERT INTO chunks(rel_path, source_kind, symbol, line_start, line_end, content, search_text, content_sha256) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                    (path, info['kind'], symbol, line_start, line_end, body, stext, csha),
                )
                conn.execute(
                    'INSERT INTO chunks_fts(rowid, symbol, rel_path, search_text) VALUES (?, ?, ?, ?)',
                    (cur.lastrowid, symbol, path, stext),
                )
            conn.execute(
                'INSERT OR REPLACE INTO sources(rel_path, source_kind, mtime_ns, size, content_sha256) VALUES (?, ?, ?, ?, ?)',
                (path, info['kind'], info['mtime_ns'], info['size'], info['sha256']),
            )
            reindexed += 1

    chunks_total = conn.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]
    return {
        'files_indexed': len(sources) - doc_errors,
        'files_reindexed': reindexed,
        'files_removed': len(removed),
        'doc_extract_errors': doc_errors,
        'chunks_total': chunks_total,
        'stale_verified': True,
    }


def _is_single_identifier(query):
    parts = query.strip().split()
    return len(parts) == 1 and bool(re.search(r'[_./-]|[A-Z][a-z]|[0-9]', parts[0]))


def _fts_query_ranks(conn, query, active_kinds):
    tokens = word_tokens(query)
    if not tokens:
        return {}
    raw_single = _is_single_identifier(query)
    safe_terms = [f'"{t}"' for t in dict.fromkeys(tokens)][:12]
    ranks = {}
    queries = []
    if raw_single:
        # A single code identifier like OLD_TOKEN_991 must match all its parts, not just "token".
        queries.append((' AND '.join(safe_terms), 1.0))
    else:
        if len(safe_terms) > 1:
            queries.append((' AND '.join(safe_terms), 1.0))
        queries.append((' OR '.join(safe_terms), 0.85))
    rank_pos = 0
    marks = ','.join('?' for _ in active_kinds)
    for fts_q, weight in queries:
        try:
            rows = conn.execute(
                'SELECT rowid, bm25(chunks_fts, 4.0, 2.5, 1.0) AS score '
                'FROM chunks_fts WHERE chunks_fts MATCH ? '
                f'AND EXISTS (SELECT 1 FROM chunks c WHERE c.id=chunks_fts.rowid AND c.source_kind IN ({marks})) '
                'ORDER BY score, rowid LIMIT 60',
                (fts_q, *sorted(active_kinds)),
            ).fetchall()
        except sqlite3.OperationalError:
            continue
        for rowid, _ in rows:
            if rowid not in ranks:
                rank_pos += 1
                ranks[rowid] = (rank_pos, weight)
    return ranks


# Bound derived data to the last active scope. Search holds INDEX_LOCK while updating it.
_WARM = {}


def _subword_ranks(rows, query, cache=None):
    q_feats = subword_features(query)
    if not q_feats:
        return {}
    saved = (cache or {}).get('features')
    n_docs = max(1, len(rows))
    if saved:
        doc_feats, df, norms = saved
    else:
        doc_feats = []
        df = Counter()
        for row in rows:
            feats = subword_features(f"{row['symbol']} {row['rel_path']} {row['content']}")
            doc_feats.append(feats)
            df.update(feats.keys())
        weights = {k: math.log((n_docs+1.0)/(v+1.0))+1.0 for k,v in df.items()}
        norms = [math.sqrt(sum((v*weights[k])**2 for k,v in features.items())) for features in doc_feats]
        if cache is not None and sum(map(len,doc_feats)) <= 1500000:
            cache['features'] = doc_feats, df, norms
    idf = {k: math.log((n_docs + 1.0) / (df.get(k, 0) + 1.0)) + 1.0 for k in q_feats}
    q_vec = {k: v * idf[k] for k, v in q_feats.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    if q_norm <= 1e-12:
        return {}
    scored = []
    for row, feats, d_norm in zip(rows, doc_feats, norms):
        dot = sum(q_vec[k] * feats[k] * idf[k] for k in q_vec if k in feats)
        if dot <= 0:
            continue
        sim = dot / max(1e-9, q_norm * d_norm)
        scored.append((sim, row['id']))
    scored.sort(reverse=True)
    return {cid: (rank, sim) for rank, (sim, cid) in enumerate(scored[:60], 1)}


def _neural_ranks(conn, rows, query, embedder, cfg, target):
    """Compute or load cached neural embeddings for all chunks and score query cosine similarity."""
    # Embeddings include path and symbol. Equal bodies in different files are distinct inputs.
    def input_text(row):
        return cfg.get('document_prefix', '') + f"{row['rel_path']} {row['symbol']}\n{row['content']}"
    rows = [dict(row, content_sha256=hashlib.sha256(input_text(row).encode('utf8')).hexdigest()) for row in rows]
    fp = hashlib.sha256(target['fingerprint'].encode('utf8')).hexdigest()
    existing = {
        r[0]: r[1]
        for r in conn.execute('SELECT content_sha256, vec FROM embeddings WHERE model_fp=?', (fp,))
    }
    missing_rows = []
    seen_missing = set()
    for row in rows:
        sha = row['content_sha256']
        if sha not in existing and sha not in seen_missing:
            seen_missing.add(sha)
            missing_rows.append(row)
    # Each transaction survives a later batch failure or worker unload.
    for start in range(0, len(missing_rows), 16):
        batch = missing_rows[start:start+16]
        blobs = embedder.embed_texts(
            [input_text(r) for r in batch],
            cfg=cfg, target=target,
        )
        if not blobs or len(blobs) != len(batch) or not all(blobs):
            return None
        with conn:
            for row, blob in zip(batch, blobs):
                if blob:
                    conn.execute(
                        'INSERT OR REPLACE INTO embeddings(content_sha256, model_fp, vec) VALUES (?, ?, ?)',
                        (row['content_sha256'], fp, blob),
                    )
                    existing[row['content_sha256']] = blob
    q_blobs = embedder.embed_texts([cfg.get('query_prefix', '') + query], cfg=cfg, target=target)
    if not q_blobs or not q_blobs[0]:
        return None
    q_vec = _unpack_vector(q_blobs[0])
    scored = []
    for row in rows:
        blob = existing.get(row['content_sha256'])
        if not blob:
            continue
        sim = _dot(q_vec, _unpack_vector(blob))
        if sim > 0.25:
            scored.append((sim, row['id']))
    scored.sort(reverse=True)
    return {cid: (rank, sim) for rank, (sim, cid) in enumerate(scored[:60], 1)}


def _stdlib_local_links(text_files_for_links, asset_names):
    """Stdlib fallback for static HTML/JS/CSS/Python local link discovery when lxml is unavailable."""
    import posixpath
    paths = set(text_files_for_links) | set(asset_names)
    links = {}

    def resolve(src, ref):
        ref = ref.strip().split('?', 1)[0].split('#', 1)[0].replace('\\', '/')
        if not ref or '://' in ref or ref.startswith('//'):
            return None
        parent = posixpath.dirname(src)
        return posixpath.normpath(ref.lstrip('/') if ref.startswith('/') else posixpath.join(parent, ref))

    for name, content in text_files_for_links.items():
        ext = Path(name).suffix.lower()
        if ext == '.html':
            for m in re.finditer(r'''<(?:script|img|link)\b[^>]*?\b(?:src|href)=['"]([^'"]+)['"]''', content, re.I):
                tgt = resolve(name, m.group(1))
                if tgt in paths:
                    links[(name, tgt)] = None
        elif ext in ('.js', '.mjs', '.ts', '.tsx', '.jsx'):
            for m in re.finditer(r'''(?:\bfrom\s+|\bimport\s*(?:\(\s*)?|\brequire\(\s*)['"](\.\.?/[^'"\n]+)['"]''', content):
                base = resolve(name, m.group(1))
                if not base:
                    continue
                tgt = next((c for c in (base, base + '.js', base + '.mjs', base + '.json', base + '/index.js') if c in paths), None)
                if tgt:
                    links[(name, tgt)] = None
        elif ext == '.py':
            try:
                tree = ast.parse(content)
            except (SyntaxError, ValueError, RecursionError):
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.level and node.module:
                    base = resolve(name, '../' * (node.level - 1) + node.module.replace('.', '/'))
                    if base:
                        tgt = next((c for c in (base + '.py', base + '/__init__.py') if c in paths), None)
                        if tgt:
                            links[(name, tgt)] = None
    return links


def _related_links(w, resolved_folder, text_files_for_links, asset_names, top_files, cache=None):
    if not resolved_folder or not text_files_for_links:
        return []
    adj = (cache or {}).get('links')
    if adj is None:
        links = {}
        try:
            w.cross_check({Path(n): (txt, None) for n, txt in text_files_for_links.items()}, asset_names, links)
        except Exception:
            links = _stdlib_local_links(text_files_for_links, asset_names)
        adj = defaultdict(set)
        incoming = defaultdict(list)
        for src, dst in links:
            incoming[resolved_folder + '/' + dst].append(resolved_folder + '/' + src)
            adj[resolved_folder + '/' + src].add(resolved_folder + '/' + dst)
            adj[resolved_folder + '/' + dst].add(resolved_folder + '/' + src)
        if cache is not None:
            cache['links'] = adj
            cache['incoming'] = incoming
    seen_top = set(top_files)
    related = []
    for path in top_files:
        for nb in sorted(adj.get(path, ())):
            if nb not in seen_top and nb not in related:
                related.append(nb)
                if len(related) >= 6:
                    return related
    return related


def search(w, folder='', query='', project='', limit=8, mode='auto', include_docs=True, include_memory=True,
           action='search', embedder=None):
    t0 = time.monotonic()
    embedder = embedder or EMBEDDER
    if action not in ('search', 'status', 'rebuild', 'clear'):
        raise w.Feedback('action must be search, status, rebuild, or clear')
    if mode not in ('auto', 'hybrid', 'lexical'):
        raise w.Feedback('mode must be auto, hybrid, or lexical')
    if not (isinstance(limit, int) and not isinstance(limit, bool) and 1 <= limit <= MAX_RESULTS):
        raise w.Feedback(f'limit must be 1 to {MAX_RESULTS}')
    if action == 'search':
        query = ' '.join(str(query or '').split())
        if not (1 <= len(query) <= MAX_QUERY_CHARS):
            raise w.Feedback(f'Supply a query of 1 to {MAX_QUERY_CHARS} characters')

    active_kinds = {'code', 'notes'}
    if include_docs:
        active_kinds.add('document')
    if include_memory:
        active_kinds.update(('handoff', 'memory'))

    # Serialize the snapshot with indexing so a queued older snapshot cannot overwrite a newer search.
    with INDEX_LOCK:
        scope_key, resolved_folder, resolved_project, sources, text_files, assets, omitted = _collect_sources(
            w, folder=folder, project=project, include_docs=include_docs, include_memory=include_memory,
        )
        db_path = _scope_db_path(w, scope_key)

        if action in ('clear','rebuild'):
            _WARM.clear()
        if action == 'clear':
            removed = db_path.exists()
            for suffix in ('', '-wal', '-shm', '-journal'):
                Path(str(db_path) + suffix).unlink(missing_ok=True)
            return {
                'action': 'clear',
                'folder': resolved_folder or None,
                'project': resolved_project or None,
                'cleared': removed,
                'elapsed_ms': round((time.monotonic() - t0) * 1000, 1),
            }

        if action == 'rebuild':
            for suffix in ('', '-wal', '-shm', '-journal'):
                Path(str(db_path) + suffix).unlink(missing_ok=True)

        conn = sqlite3.connect(str(db_path))
        try:
            _init_db(conn)
            stats = _sync_index(w, conn, sources, managed_kinds=active_kinds)
            stats['omitted_count'] = len(omitted)
            if omitted: stats['omitted'] = list(dict.fromkeys(omitted))[:12]
            if action in ('status', 'rebuild'):
                return {
                    'action': action,
                    'folder': resolved_folder or None,
                    'project': resolved_project or None,
                    'index_stats': stats,
                    'embedder': embedder.status(),
                    'reversible_index': True,
                    'elapsed_ms': round((time.monotonic() - t0) * 1000, 1),
                }

            placeholders = ','.join('?' for _ in active_kinds)
            raw_rows = conn.execute(
                f'SELECT id, rel_path, source_kind, symbol, line_start, line_end, content, content_sha256 '
                f'FROM chunks WHERE source_kind IN ({placeholders})',
                tuple(sorted(active_kinds)),
            ).fetchall()
            rows = [
                dict(id=r[0], rel_path=r[1], source_kind=r[2], symbol=r[3],
                     line_start=r[4], line_end=r[5], content=r[6], content_sha256=r[7])
                for r in raw_rows
            ]
            by_id = {r['id']: r for r in rows}
            # Never trust size or time alone. Include paths, symbols, order, file hashes and assets.
            warm_key = (db_path, tuple((r['id'],r['rel_path'],r['symbol'],r['content_sha256']) for r in rows),
                        tuple((path,info['sha256']) for path,info in sources.items()),frozenset(assets))
            if _WARM.get('key') != warm_key:
                _WARM.clear()
                _WARM['key'] = warm_key
            cache = _WARM.setdefault('data', {})
            neural_warning = None

            lex_ranks = {cid: val for cid, val in _fts_query_ranks(conn, query, active_kinds).items() if cid in by_id}
            cfg = embedder._cfg()
            effective_mode = cfg['mode'] if mode == 'auto' else mode
            neural_ranks = {}
            subword_ranks = {}
            retrieval_mode = 'lexical_bm25'

            if effective_mode != 'lexical' and rows:
                subword_ranks = _subword_ranks(rows, query, cache)
                target = embedder.resolve_target(cfg)
                if target.get('ready'):
                    neural = _neural_ranks(conn, rows, query, embedder, cfg, target)
                    if neural is None:
                        neural_warning = 'Embedding request failed. Partial batches saved. Used local lexical and subword matching.'
                    else:
                        neural_ranks = neural
                        retrieval_mode = 'hybrid_neural'
                if retrieval_mode == 'lexical_bm25':
                    retrieval_mode = 'hybrid_subword'
        finally:
            conn.close()

    q_lower = query.casefold()
    candidate_ids = set(lex_ranks) | set(neural_ranks) | set(subword_ranks)
    # Also include exact literal substring or symbol hits that FTS/vector might miss (e.g. punctuation/codes).
    for row in rows:
        if q_lower in row['content'].casefold() or q_lower in row['symbol'].casefold():
            candidate_ids.add(row['id'])

    single_id = _is_single_identifier(query)
    min_subword = 0.40 if single_id else 0.08
    w_subword = 0.40 if retrieval_mode == 'hybrid_neural' else 0.75
    scored = []
    for cid in candidate_ids:
        row = by_id[cid]
        score = 0.0
        signals = []
        if cid in lex_ranks:
            rank, weight = lex_ranks[cid]
            score += weight / (RRF_K + rank)
            signals.append('bm25')
        if cid in neural_ranks:
            rank, sim = neural_ranks[cid]
            if cid in lex_ranks or not single_id or sim >= 0.55:
                score += 1.0 / (RRF_K + rank)
                signals.append('neural')
        if cid in subword_ranks:
            rank, sim = subword_ranks[cid]
            if sim >= min_subword:
                score += w_subword / (RRF_K + rank)
                signals.append('subword')
        sym_fold = row['symbol'].casefold()
        if q_lower == sym_fold or (len(q_lower) >= 3 and q_lower in sym_fold):
            score += 0.025
            signals.append('symbol')
        elif len(q_lower) >= 3 and q_lower in row['content'].casefold():
            score += 0.015
            signals.append('literal')
        if signals:
            scored.append((score, row, signals))

    scored.sort(key=lambda item: (-item[0], item[1]['rel_path'], item[1]['line_start']))

    # Diversify: at most 2 chunks per file in first pass, then fill if slots remain.
    selected = []
    per_file = Counter()
    overflow = []
    for entry in scored:
        path = entry[1]['rel_path']
        if per_file[path] < 2:
            selected.append(entry)
            per_file[path] += 1
            if len(selected) >= limit:
                break
        else:
            overflow.append(entry)
    for entry in overflow:
        if len(selected) >= limit:
            break
        selected.append(entry)

    results = []
    char_budget = 10500
    used_chars = 0
    for score, row, signals in selected:
        snippet = row['content'].strip()
        if len(snippet) > 460:
            found = snippet.casefold().find(q_lower)
            if found < 0:
                found = min((pos for word in word_tokens(query)
                             if (pos := snippet.casefold().find(word)) >= 0), default=0)
            start = max(0, min(found - 90, len(snippet) - 454))
            snippet = ('...' if start else '') + snippet[start:start+454] + ('...' if start+454 < len(snippet) else '')
        item = {
            'file': row['rel_path'],
            'source_kind': row['source_kind'],
            'symbol': row['symbol'],
            'line_start': row['line_start'],
            'line_end': row['line_end'],
            'score': round(score, 5),
            'matched_by': signals,
            'sha256_prefix': row['content_sha256'][:12],
            'snippet': snippet,
        }
        cost = len(w.js(item))
        if results and used_chars + cost > char_budget:
            break
        used_chars += cost
        results.append(item)

    top_files = list(dict.fromkeys(r['file'] for r in results))
    related = _related_links(w, resolved_folder, text_files, assets, top_files, cache)

    callers = []
    for hint in code_calls.related(results, resolved_folder, text_files, cache):
        if len(w.js(callers+[hint])) <= 1200:
            callers.append(hint)
    used_by = []
    for path in top_files:
        refs = cache.get('incoming',{}).get(path,[])
        if refs:
            entry = dict(file=path, referenced_by=refs[:5], total=len(refs))
            if len(w.js(used_by+[entry]))>1500:
                break
            used_by.append(entry)
    stats['retrieval_mode'] = retrieval_mode
    if neural_warning: stats['warning'] = neural_warning
    return {
        'folder': resolved_folder or None,
        'project': resolved_project or None,
        'query': query,
        'retrieval_mode': retrieval_mode,
        'result_count': len(results),
        'results': results,
        'related_files': related,
        **({'possible_callers': callers} if callers else {}),
        **({'static_references': used_by} if used_by else {}),
        'index_stats': stats,
        'elapsed_ms': round((time.monotonic() - t0) * 1000, 1),
        'next_step': (
            'Use read_file with the cited file and line_start..line_end before editing. '
            'Check related_files for linked dependencies.'
            if results else
            'No matching chunks found. Try broader terms, project_map with any_of, or list_files.'
        ),
    }


def register(w):
    @w.tool()
    def search_project(
        folder: str = '',
        query: str = '',
        project: str = '',
        limit: int = 8,
        mode: Literal['auto', 'hybrid', 'lexical'] = 'auto',
        include_docs: bool = True,
        include_memory: bool = True,
        action: Literal['search', 'status', 'rebuild', 'clear'] = 'search',
    ) -> str:
        """Hybrid local search across one project's code, PDF/DOCX/XLSX, WORKSHOP.md, handoffs and memory (CPU, SHA-256 fresh). Pass folder and/or project with query for cited file:line passages and related_files."""
        return w.js(search(
            w, folder=folder, query=query, project=project, limit=limit,
            mode=mode, include_docs=include_docs, include_memory=include_memory, action=action,
        ))

    return search_project


def _interactive_configure():
    cfg = load_settings()
    print('Current Glimmer Workshop Hybrid RAG settings:')
    print(json.dumps(EMBEDDER.status(), indent=2))
    print('\nPress Enter to keep any existing value. Local paths stay on this PC only.')
    mode = input(f"Mode [auto/hybrid/lexical] ({cfg['mode']}): ").strip().lower()
    if mode:
        cfg['mode'] = mode
    device = input(f"Embedding device [cpu/gpu] ({cfg['device']}): ").strip().lower()
    if device:
        cfg['device'] = device
    model = input(f"Optional embedding GGUF path ({cfg['embedding_model_path'] or 'auto-discover Models/Embeddings'}): ").strip().strip('"')
    if model:
        cfg['embedding_model_path'] = '' if model.lower() == 'auto' else model
    ttl = input(f"Idle auto-unload seconds ({cfg['idle_ttl_seconds']}): ").strip()
    if ttl:
        cfg['idle_ttl_seconds'] = int(ttl)
    save_settings(cfg)
    print('\nSaved RAG settings.json. Updated status:')
    print(json.dumps(EMBEDDER.status(), indent=2))


def main():
    parser = argparse.ArgumentParser(description='Manage Glimmer Workshop local Hybrid RAG settings.')
    parser.add_argument('--status', action='store_true', help='Print current RAG embedding backend status.')
    parser.add_argument('--interactive', action='store_true', help='Interactively edit RAG settings.json.')
    parser.add_argument('--unload', action='store_true', help='Unload any running embedding worker.')
    args = parser.parse_args()
    if args.interactive:
        _interactive_configure()
        return
    if args.unload:
        print(json.dumps(EMBEDDER.unload(), indent=2))
        return
    print(json.dumps(EMBEDDER.status(), indent=2))


if __name__ == '__main__':
    main()
