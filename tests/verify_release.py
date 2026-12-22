"""Verify a pristine public checkout. Uses only the Python standard library."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "SHA256SUMS"


def safe_file(name):
    path = PurePosixPath(name)
    p = ROOT / path
    if not name or "\\" in name or ":" in name or path.is_absolute() or ".." in path.parts or p.resolve() != p or not p.is_relative_to(ROOT):
        raise ValueError("Unexpected manifest path " + name)
    return p


def verify():
    checked = set()
    errors = []
    for line in MANIFEST.read_text(encoding="utf8").splitlines():
        digest, sep, name = line.partition("  ")
        if not sep or name in checked or len(digest) != 64:
            raise ValueError("Malformed or repeated checksum entry")
        p = safe_file(name)
        checked.add(name)
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            errors.append(name)
    if errors:
        raise SystemExit("Missing or modified release files\n" + "\n".join(errors))
    w = ROOT / "outputs/Glimmer-Studio"
    for name in ("AGENTS.md", "HANDOFF.md", "docs/SETUP.md", "docs/OPERATIONS.md",
                 "tests/verify_release.py", "outputs/Glimmer-Studio/defaults.json"):
        if name not in checked:
            raise ValueError("Missing manifest entry " + name)
    if (ROOT / ".git").exists():
        paths = set(subprocess.check_output(["git","ls-files","-z"], cwd=ROOT).decode("utf8").split("\0"))
        if paths - {"", "SHA256SUMS"} != checked:
            raise ValueError("Tracked file list differs from the manifest")
    env = json.loads((ROOT / "evidence/workshop-environment.json").read_bytes())
    card = json.loads((w / "defaults.json").read_bytes())
    match = env["workshop"]
    for key in ("temperature", "thinkingEffort", "webSearch", "webFetch", "codeTools", "deepResearch", "mcpTools"):
        if card[key] != match[key]:
            raise ValueError("Published assistant setting mismatch " + key)
    if card["mcpServers"] or len(card["starters"]) != match["starters"]:
        raise ValueError("Unexpected local IDs or starter count")
    if json.loads((w / "Research settings.json").read_bytes())["safe_search"] != match["development_default_safe_search"]:
        raise ValueError("Search default differs from the reference")
    if (w / "AGENTS.md").read_bytes() != (ROOT / "AGENTS.md").read_bytes():
        raise ValueError("Owner rules differ")
    if json.loads((ROOT / "work/tools/package.json").read_bytes())["dependencies"]["playwright"] != env["browser"]["playwright"]:
        raise ValueError("Browser dependency differs from the reference")
    print(f"PASS {len(checked)} release files, rules and portable defaults")


def refresh():
    # Only hash the Git index, so untracked working data never enters the list.
    names = subprocess.check_output(["git","ls-files","-z"], cwd=ROOT).decode("utf8").split("\0")
    rows = []
    for name in sorted(set(names) - {"", "SHA256SUMS"}):
        safe_file(name)
        data = subprocess.check_output(["git","show",":"+name], cwd=ROOT)
        rows.append(hashlib.sha256(data).hexdigest() + "  " + name)
    MANIFEST.write_bytes(("\n".join(rows)+"\n").encode("utf8"))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--refresh-from-index", action="store_true", help="Maintainers only. Regenerate SHA256SUMS from reviewed staged files.")
    if args.parse_args().refresh_from_index:
        refresh()
    verify()
