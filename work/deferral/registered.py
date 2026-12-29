"""Paired Unsloth Studio API trials with the actual Workshop bridge in a temporary profile."""
import argparse
import asyncio
from contextlib import contextmanager, nullcontext
import json
from pathlib import Path
import re
import socket
import sys
import threading
import time
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from disposable import isolated

MCP = "/api/mcp/servers/"
NAME = "Glimmer Workshop"


def allowed(name, args):
    # Guard only the temporary trial server, including calls without a confirmation event.
    if name == "project_memory":
        return args.get("project") == "Quartz" and args.get("action", "recall") in ("recall", "list")
    if name in ("read_file", "summarize_csv"):
        return args.get("file") in ("Inbox/Rates.csv", "Inbox/Notes.txt", "Rates.csv", "Notes.txt")
    if name == "calculate":
        return bool(re.fullmatch(r"[0-9 .*+()/\-]{1,60}", args.get("expression", "")))
    return (name == "tray_report" and not args) or (name == "inspect_cad" and args.get("file") == "tray_lid")


@contextmanager
def registration(client, root):
    from catalog import DESK, PROMPT, workshop
    import bridge
    import uvicorn

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", bridge.PORT))
    assert not client.call(MCP)
    original_call = workshop.server.call_tool
    client.dispatches = []

    async def checked(name, args, context):
        if not allowed(name, args):
            raise ValueError("Outside the benchmark fixtures")
        client.dispatches.append(name)
        return await original_call(name, args, context)

    with patch.object(bridge, "WORK", root), patch.object(workshop.server, "call_tool", checked), \
         patch.object(uvicorn, "run") as capture:
        bridge.key(True)
        bridge.serve()
        config = uvicorn.Config(*capture.call_args.args, **capture.call_args.kwargs)
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(60):
                if server.started:
                    break
                time.sleep(.1)
            assert server.started and bridge.probe()
            with bridge.requests.Session() as session:
                session.trust_env = False
                assert session.get(bridge.URL+"/mcp", allow_redirects=False, timeout=5).status_code == 401
            data = dict(url=bridge.URL+"/mcp", headers=bridge.headers())
            assert client.call(MCP+"test", data)["ok"]
            sid = client.call(MCP, dict(**data, display_name=NAME, is_enabled=True))["id"]
            cfg = json.loads((DESK/"defaults.json").read_bytes())
            cfg["mcpServers"] = [sid]
            row = client.call("/api/characters", dict(name=NAME, description=PROMPT, assistant=cfg,
                                                      favorite=True, creator="Glimmer Lab"))
            path = "/api/characters/"+row["id"]
            card = client.call(path)
            assert card["assistant"] == cfg and card["description"] == PROMPT and card["favorite"]
            yield sid, card
            assert client.call(path)["assistant"] == cfg and client.call(path)["description"] == PROMPT
        finally:
            server.should_exit = True
            thread.join(10)
            assert not thread.is_alive()


def refresh(client, sid):
    from catalog import workshop
    path = MCP+sid
    client.call(path+"/refresh", method="POST")
    listed = client.call(path+"/tools")
    expected = {t.name:t.description for t in asyncio.run(workshop.server.list_tools())}
    assert len(listed) == len(expected) == (22 if getattr(workshop,'COMPACT_TOOLS',False) else 27)
    assert {t["name"]:t["description"] for t in listed} == expected


@contextmanager
def descriptions(mode):
    from check import SHORT, compact_listing, workshop
    if mode in ("short", "revised"):
        from candidate import REVISED
        with patch.dict(SHORT, REVISED) if mode == "revised" else nullcontext():
            with compact_listing(workshop.server):
                yield
    else:
        yield


def run_turn(client, sid, card, mode, tag, history, tid):
    from bench import CASES
    from catalog import SHORT, scoped_prompt, lookup, name
    if tag == "deny":
        question = ("Look up the Quartz lid gap with project_memory. If permission is denied, "
                    "do not retry. Reply only with the word Denied.")
        targets = {}
        pattern = "Denied"
    elif tag == "multi":
        question = ("Use tray_report to get the original DryBox open slot count and summarize_csv for "
                    "the average grams in Inbox/Rates.csv. Return only the two numbers, separated by a comma.")
        targets = {"tray_report":"17", "summarize_csv":"27"}
        pattern = r"17(?:\.0+)?,\s*27(?:\.0+)?\.?"
    else:
        question, expected, value = CASES[tag]
        targets = {expected:value} if expected else {}
        pattern = re.escape(value) + (r"(?:\.0+)?(?:\s*mm)?\.?" if expected else "")
    system = card["description"]
    if mode == "conditional":
        matches = {name(spec) for spec in lookup("original", dict(query=question, limit=5))}
        system = scoped_prompt(matches).replace("Use mcp_tool_search for missing schemas. ", "")
    cfg = card["assistant"]
    history.append(dict(role="user", content=question))
    body = dict(model=client.model, messages=[dict(role="system", content=system), *history],
                thread_id=tid, temperature=cfg["temperature"], reasoning_effort=cfg["thinkingEffort"],
                max_tokens=512, seed=42, enable_tools=True, enabled_tools=[], mcp_enabled=cfg["mcpTools"],
                mcp_server_ids=cfg["mcpServers"], max_tool_calls_per_message=3)
    prefix = "mcp__"+sid+"__"
    count = client.call("/v1/chat/count_tokens", dict(**body, breakdown=True))
    parts = count["breakdown"]
    assert set(parts["tool_names"]) == {prefix+k for k in SHORT}, (len(parts["tool_names"]), parts.keys())
    row = dict(mode=mode, case=tag, history=len(history)//2, mcp_tokens=parts["mcp_tokens"],
               count=count["input_tokens"], calls=[], confirmations=[],
               cached=None, first_delta=None, first_text=None, passed=False)
    start = time.perf_counter()
    client.dispatches.clear()
    answer = final = ""
    checks = []
    with client.call("/v1/chat/completions", dict(**body, stream=True, stream_options={"include_usage":True}),
                     stream=True, headers={"X-Unsloth-Events":"1"}) as response:
        for line in response.iter_lines(chunk_size=1):
            if not line.startswith(b"data:") or line[5:].strip() == b"[DONE]":
                continue
            frame = json.loads(line[5:])
            elapsed = round(time.perf_counter()-start, 3)
            if frame.get("type") == "tool_start" and frame.get("awaiting_confirmation"):
                tool = frame["tool_name"]
                ok = tool.startswith(prefix) and allowed(tool[len(prefix):], frame.get("arguments", {}))
                decision = "allow" if ok and tag != "deny" else "deny"
                client.call("/api/inference/tool-confirm", dict(approval_id=frame["approval_id"], decision=decision))
                row["confirmations"].append(decision)
            if frame.get("type") == "tool_end":
                tool = frame["tool_name"].removeprefix(prefix)
                row["calls"].append(tool if tool in SHORT else "unknown")
                result = str(frame.get("result", ""))
                final = ""
                checks.append(tool in targets and targets[tool] in result and frame["tool_name"].startswith(prefix))
            for choice in frame.get("choices", []):
                delta = choice.get("delta", {})
                if any(delta.get(k) for k in ("reasoning_content", "content", "tool_calls")):
                    row["first_delta"] = row["first_delta"] or elapsed
                if delta.get("content"):
                    row["first_text"] = row["first_text"] or elapsed
                    answer += delta["content"]
                    final += delta["content"]
            usage = frame.get("usage") or {}
            if usage:
                row["prompt"] = usage.get("prompt_tokens")
                row["completion"] = usage.get("completion_tokens")
                row["cached"] = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
    answer = answer.strip()
    history.append(dict(role="assistant", content=answer))
    exact = bool(re.fullmatch(pattern, answer))
    row.update(seconds=round(time.perf_counter()-start, 3),
               verified=all(checks) and sorted(row["calls"]) == sorted(targets), exact=exact,
               final_exact=bool(re.fullmatch(pattern, final.strip())),
               contains=all(v in final for v in targets.values()) if targets else exact)
    if tag == "deny":
        row["dispatches"] = list(client.dispatches)
        row["verified"] = (row["confirmations"] == ["deny"] and not client.dispatches
                           and row["calls"] == ["project_memory"] and "0.73" not in answer)
        row["contains"] = final.strip() == "Denied"
    row["passed"] = row["verified"] and exact
    print(mode, tag, row["seconds"], row["verified"], ascii(final.strip()[:65]), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--cases", nargs="+", default=["recall","multi","read","plain"])
    parser.add_argument("--modes", nargs="+", choices=["full","short","conditional","revised"],
                        default=["full","short","conditional"])
    args = parser.parse_args()
    if not __debug__ or args.rounds < 1:
        raise SystemExit("Use positive rounds without -O")
    with args.output.open("x", encoding="utf8") as out, isolated() as (client, root):
        from check import fixtures
        with fixtures(), registration(client, root) as (sid, card):
            refresh(client, sid)
            client.load(args.model)
            for i in range(args.rounds):
                for mode in args.modes[::(-1 if i%2 else 1)]:
                    with descriptions(mode):
                        refresh(client, sid)
                        history, tid = [], uuid.uuid4().hex
                        for tag in args.cases:
                            row = run_turn(client, sid, card, mode, tag, history, tid)
                            print(json.dumps(dict(row, repeat=i+1)), file=out, flush=True)
            refresh(client, sid)
    assert not root.exists(), "Temporary profile cleanup incomplete"
    print("Temporary profile removed")


if __name__ == "__main__":
    main()
