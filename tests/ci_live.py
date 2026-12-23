"""Disposable hosted Windows machines only. Real Unsloth Studio, real upgrade, small real model.

Registers the stable release, updates it with source_update.py, then lets a small CPU model
use the tools through Unsloth Studio's own chat loop. Small-model skill is not a pass criterion.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("This test runs only on a disposable hosted Windows runner.")
import requests

NEW = Path(__file__).resolve().parents[1]
OLD = Path(sys.argv[1]).resolve()
MODEL = Path(sys.argv[2]).resolve()
BACKEND = Path(sys.prefix)/"Lib/site-packages/studio/backend"
BASE = "http://127.0.0.1:8888"
PY = [sys.executable, "-I", "-B", "-X", "utf8"]


def step(text):
    print(f"\n== {time.strftime('%H:%M:%S')} {text}", flush=True)


def source_facts():
    step("Limits in the installed Unsloth Studio source")
    pattern = re.compile(r"(max_tool_calls_per_message|MCP_\w*TIMEOUT|read_timeout|tool_timeout|MAX_TOOL_\w+|_TIMEOUT\w*)\s*[:=]", re.I)
    for name in ("core/inference", "routes", "models", "core/mcp"):
        for p in sorted((BACKEND/name).rglob("*.py")) if (BACKEND/name).is_dir() else ():
            for number, line in enumerate(p.read_text("utf8", "replace").splitlines(), 1):
                if pattern.search(line) and ("mcp" in (str(p)+line).lower() or "tool" in line.lower()):
                    print(f"{p.relative_to(BACKEND)}:{number} {line.strip()[:150]}")


def main():
    source_facts()
    log = open(Path(os.environ["RUNNER_TEMP"])/"studio.log", "w")
    env = dict(os.environ, PATH=str(Path(sys.prefix)/"Lib/site-packages/torch/lib")+os.pathsep+os.environ["PATH"], PYTHONUTF8="1")
    subprocess.Popen([*PY, str(BACKEND/"run.py"), "--host", "127.0.0.1", "--port", "8888", "--no-cloudflare", "--silent"],
                     env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    plain = requests.Session()
    plain.trust_env = False
    for _ in range(120):
        try:
            if plain.get(BASE+"/api/health", timeout=2).ok:
                break
        except requests.RequestException:
            time.sleep(1)
    else:
        raise SystemExit("Unsloth Studio did not start")
    from unsloth_cli.commands import start as cli
    api = requests.Session()
    api.trust_env = False
    api.headers["Authorization"] = "Bearer "+cli._agent_api_key(BASE, None)

    def call(path, data=None, method=None):
        reply = api.request(method or ("GET" if data is None else "POST"), BASE+path, json=data, timeout=600, allow_redirects=False)
        reply.raise_for_status()
        return reply.json()
    step("Load the small model")
    call("/api/inference/load", dict(model_path=str(MODEL), max_seq_length=49152, gpu_memory_mode="auto", n_parallel=1,
                                     cache_type_kv="q8_0", disable_vision=True, speculative_type="off"))
    print({k: v for k, v in cli._model_status(BASE, api.headers["Authorization"][7:]).items() if k in ("active_model", "context_length")})

    step("Register the stable release")
    desk = OLD/"outputs/Glimmer-Studio"
    for name in ("Inbox", "Results"):
        (desk/name).mkdir(exist_ok=True)
    (desk/"Inbox/mine.txt").write_text("private")
    for action in ("inventory", "connect", "setup"):
        subprocess.run([*PY, str(OLD/"work/studio_admin.py"), action], check=True, cwd=OLD, stdout=subprocess.DEVNULL)
    sid = json.loads((OLD/"work/studio-install/server.json").read_bytes())["id"]
    cid = json.loads((OLD/"work/studio-install/character.json").read_bytes())["id"]
    assert len(call(f"/api/mcp/servers/{sid}/tools")) == 21
    card = call("/api/characters/"+cid)
    call("/api/characters/"+cid, dict(description=card["description"]+"\nCall the owner Sam."), "PATCH")
    # An owner edit to a released file must be reported and kept in the backup.
    with (desk/"Start here.md").open("a", encoding="utf8") as f:
        f.write("\nMy own note\n")

    step("Update it to this checkout")
    done = subprocess.run([*PY, str(NEW/"work/source_update.py"), str(OLD)], input="y\ny\n", text=True, encoding="utf8",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
    print(done.stdout)
    assert done.returncode == 0 and "Start here.md. Your version is in the backup" in done.stdout
    names = {t["name"] for t in call(f"/api/mcp/servers/{sid}/tools")}
    assert len(names) == 27 and {"run_project", "apply_project", "track_task", "import_github"} <= names
    after = call("/api/characters/"+cid)
    assert after["assistant"] == card["assistant"] and "run_project" in after["description"]
    assert after["description"].rstrip().endswith("Call the owner Sam.")
    assert (desk/"Inbox/mine.txt").read_text() == "private"
    print("PASS real 1.6.3 registration updated to RC3 with 27 tools, owner settings, prompt line and files kept")

    step("Restore, then update again")
    subprocess.run([*PY, str(NEW/"work/source_update.py"), str(OLD), "--restore", "--files-only"], input="y\n", text=True, check=True, timeout=120)
    assert "My own note" in (desk/"Start here.md").read_text("utf8") and not (desk/"project_run.py").exists()
    subprocess.run([*PY, str(NEW/"work/source_update.py"), str(OLD), "--files-only"], input="y\n", text=True, check=True, timeout=120)
    print("PASS restore and repeat update")

    if "--no-chat" in sys.argv:
        return
    if (desk/"speed_tune.py").is_file():
        step("Speed tuner against the real load API. A processor-only machine, so the numbers mean nothing")
        subprocess.run([*PY, "-u", str(desk/"speed_tune.py"), "--quick", "--yes", "--model", str(MODEL)], check=True, timeout=1500)
        rows = json.loads((desk/"Speed results.json").read_bytes())
        tried = {r["name"]: r.get("skipped", "measured") for r in rows}
        print(tried)
        assert tried["Current settings"] == "measured" and tried["Prompt batch 1024"] == "measured"
        assert call("/api/inference/status")["active_model"]
        print("PASS speed tuner loads, measures and restores")
    step("Chat through Unsloth Studio's own tool loop")
    shop = desk/"Inbox/Shop"
    shop.mkdir()
    (shop/"shop.py").write_text("def total(rows):\n    return sum(r['price'] for r in rows)\n")
    (shop/"test_shop.py").write_text("import unittest\nfrom shop import total\nclass T(unittest.TestCase):\n    def test_qty(self):\n        self.assertEqual(total([dict(price=3, qty=4)]), 12)\n")
    (desk/"Inbox/Slow").mkdir()
    (desk/"Inbox/Slow/slow.py").write_text("import time\ntime.sleep(150)\nprint('finished slowly')\n")

    def chat(question, limit):
        body = dict(model=call("/api/inference/status")["active_model"], thread_id=uuid.uuid4().hex, stream=True, temperature=0.15,
                    messages=[dict(role="system", content=after["description"]), dict(role="user", content=question)],
                    reasoning_effort="low", enable_tools=True, enabled_tools=[], mcp_enabled=True, mcp_server_ids=[sid], max_tokens=3000)
        start, seen, answer = time.monotonic(), [], ""
        with api.post(BASE+"/v1/chat/completions", json=body, stream=True, timeout=1500, headers={"X-Unsloth-Events": "1"}) as reply:
            reply.raise_for_status()
            for line in reply.iter_lines(chunk_size=1):
                if time.monotonic()-start > limit:
                    print("Time limit for this chat")
                    break
                if not line.startswith(b"data:") or line[5:].strip() == b"[DONE]":
                    continue
                event = json.loads(line[5:])
                if event.get("type") == "tool_start":
                    ask = bool(event.get("awaiting_confirmation"))
                    seen.append([event["tool_name"].split("__")[-1], ask, None])
                    print("  call", seen[-1][0], "approval asked:", ask, json.dumps(event.get("arguments"))[:260], flush=True)
                    if ask:
                        call("/api/inference/tool-confirm", dict(approval_id=event["approval_id"], decision="allow"))
                if event.get("type") == "tool_end":
                    text = str(event.get("result", ""))
                    print("  result", round(time.monotonic()-start), "s", text[:420].replace("\n", " "), flush=True)
                    if seen:
                        seen[-1][2] = text
                    answer = ""
                for choice in event.get("choices", []):
                    answer += (choice.get("delta") or {}).get("content") or ""
        print("  answer", answer[:700].replace("\n", " "))
        return seen, answer
    results = {}
    if "--fix-only" not in sys.argv:
        results["slow"] = chat('Call run_project with folder "Inbox/Slow", commands ["python slow.py"] and timeout_seconds 200. Report its output.', 1500)
    results["fix"] = chat("The tests in Inbox/Shop fail. Find the bug, fix it and show that the tests pass.", 2100)
    print(json.dumps({k: [[c[0], c[1]] for c in v[0]] for k, v in results.items()}))
    if "slow" in results:
        ran = [c for c in results["slow"][0] if c[0] == "run_project" and c[2]]
        assert ran, "The model never reached run_project"
        print("SLOW RUN", "finished" if any("finished slowly" in c[2] for c in ran) else "was cut off: "+ran[-1][2][:300])
    hidden = [c for v in results.values() for c in v[0] if c[0] == "mcp_tool_search"]
    print("TOOLS LISTED DIRECTLY" if not hidden else "TOOLS HIDDEN BEHIND SEARCH")
    assert not hidden
    copies = sorted((desk/"Results").glob("Code-*/shop.py"), key=lambda p: p.stat().st_mtime)
    check = "import sys; sys.path.insert(0, sys.argv[1]); from shop import total; assert total([dict(price=3, qty=4)]) == 12"
    fixed = bool(copies) and subprocess.run([sys.executable, "-B", "-c", check, str(copies[-1].parent)], capture_output=True).returncode == 0
    claimed = [c for c in results["fix"][0] if c[0] == "run_project" and c[2] and '"passed": true' in c[2]]
    print("SMALL MODEL FIX", "correct" if fixed else "not solved. Informational only")
    assert fixed or not claimed, "A run was reported as passed although the bug is still there"
    if (desk/"learning_admin.py").is_file():
        shown = subprocess.run([*PY, str(desk/"learning_admin.py")], input="\n", text=True, encoding="utf8", capture_output=True, timeout=60)
        print(shown.stdout[:2500])
        assert shown.returncode == 0 and "tool calls" in shown.stdout, shown.stderr[-400:]
    print("PASS live tool loop")


if __name__ == "__main__":
    main()
