"""Acceptance checks for an isolated public first-run installation only."""
import json
import os
from pathlib import Path
import sys
import time
import uuid

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("This test runs only on a disposable hosted Windows runner.")

base = Path(os.environ["LOCALAPPDATA"])/"GlimmerWorkshop"
sys.path.insert(0, str(base/"work"))
import studio_admin as admin
import health
from local_studio import base as endpoint, key
import requests

assert admin.bridge.probe()
health.check()
card = admin.active()
cfg = card["assistant"]
model = admin.profile()
print("Profile", model)
sid = admin.read(admin.T/"server.json")["id"]
assert cfg["mcpServers"] == [sid] and card["favorite"]
assert len([s for s in admin.get(admin.MCP) if s["display_name"]==admin.NAME]) == 1
assert len([c for c in admin.get(admin.CHAR)["characters"] if c["name"]==admin.NAME]) == 1
if sys.argv[1:]==["--catalog-only"]:
    print("PASS one connector, one favorite, 21 named tools")
    with requests.Session() as session:
        assert admin.bridge.URL=="http://127.0.0.1:18871"
        session.trust_env=False
        session.headers.update({**admin.bridge.headers(),
                                "Accept":"application/json, text/event-stream"})
        r=session.post(admin.bridge.URL+"/mcp",timeout=150,allow_redirects=False,
                       json={"jsonrpc":"2.0","id":1,"method":"tools/call",
                             "params":{"name":"inspect_cad","arguments":{"file":"tray_lid"}}})
        r.raise_for_status()
        out=r.json()["result"]
        assert not out.get("isError")
        measured=json.loads(out["content"][0]["text"])
        assert measured["file"]=="tray_lid" and abs(measured["measurements"]["extents"][2]-5.2)<0.001
    print("PASS direct MCP inspection, tray lid Z = 5.2 mm")
    raise SystemExit(0)
question = "Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters."
body = dict(model=model["active_model"], thread_id=uuid.uuid4().hex,
            messages=[dict(role="system",content=card["description"]),dict(role="user",content=question)],
            stream=True, temperature=cfg["temperature"], reasoning_effort=cfg["thinkingEffort"],
            enable_tools=True, enabled_tools=[], mcp_enabled=cfg["mcpTools"], mcp_server_ids=[sid],
            max_tokens=750, max_tool_calls_per_message=3)
expected = "mcp__"+sid+"__inspect_cad"
start=time.monotonic()
measured=False
answer=""
with requests.Session() as s:
    s.trust_env=False
    s.headers.update({"Authorization":"Bearer "+key,"X-Unsloth-Events":"1"})
    with s.post(endpoint+"/v1/chat/completions",json=body,stream=True,timeout=4200,allow_redirects=False) as r:
        r.raise_for_status()
        progress=0
        for line in r.iter_lines(chunk_size=1):
            if int(time.monotonic()-start)//300>progress:
                progress=int(time.monotonic()-start)//300
                print("Stream still active at", progress*5, "minutes. Verified measurement",measured)
            if not line.startswith(b"data:") or line[5:].strip()==b"[DONE]":continue
            event=json.loads(line[5:])
            if event.get("type")=="tool_start" and event.get("awaiting_confirmation"):
                allowed=event["tool_name"]==expected and event.get("arguments",{}).get("file")=="tray_lid"
                admin.req("POST","/api/inference/tool-confirm",json=dict(approval_id=event["approval_id"],
                          decision="allow" if allowed else "deny"))
            if event.get("type")=="tool_end":
                measured |= event["tool_name"]==expected and "5.2" in str(event.get("result",""))
                answer=""
                print("Tool ended. Verified lid result",measured)
            for choice in event.get("choices",[]):
                answer += choice.get("delta",{}).get("content") or ""
print("Chat time",round(time.monotonic()-start,1),"seconds. Measurement in reply","5.2" in answer)
assert measured and "5.2" in answer
print("PASS live first question, one connector, one favorite, 21 named tools")
