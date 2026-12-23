"""Exact size of the tool list with the real Glimmer tokenizer. Needs internet for tokenizer.json."""
import asyncio
import json
from pathlib import Path
import sys
import urllib.request

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"outputs/Glimmer-Studio"))
import workshop as w

for repo in ("unsloth/Muse-Glimmer-1.5-30B", "unsloth/Muse-Glimmer-30B"):
    try:
        with urllib.request.urlopen(f"https://huggingface.co/{repo}/resolve/main/tokenizer.json", timeout=60) as reply:
            tokenizer = Tokenizer.from_str(reply.read().decode("utf8"))
        break
    except OSError as exc:
        print(repo, exc)
else:
    raise SystemExit("No tokenizer available")
tools = asyncio.run(w.server.list_tools())
text = json.dumps([dict(type="function", function=dict(name="mcp__0123456789abcdef__"+t.name,
                  description="[Glimmer Workshop] "+t.description, parameters=t.input_schema)) for t in tools], separators=(",", ":"))
count = lambda s: len(tokenizer.encode(s, add_special_tokens=False).ids)
prompt = (Path(w.ROOT)/"Instructions.txt").read_text("utf8").strip()
print(repo, "| tools", len(tools), "| characters", len(text), "| tokens", count(text), "| per character", round(count(text)/len(text), 4), "| instructions", count(prompt))
assert count(text) <= 49152*.1, "Unsloth Studio would hide every tool at 49,152 context"
