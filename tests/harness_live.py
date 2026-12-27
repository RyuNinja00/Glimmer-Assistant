"""Live, synthetic local API comparison. Run once per source tree, without a registered helper."""
import argparse
import asyncio
import json
import logging
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

import requests
from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--tree", type=Path, default=ROOT)
parser.add_argument("--cases", nargs="+")
parser.add_argument("--stream", action="store_true", help="Stream responses with a per-case thread ID and usage counters.")
parser.add_argument("--effort", choices=("low", "medium", "high", "none"), default="medium",
                    help="Requested effort for this comparison only. The provider decides what is supported.")
parser.add_argument("--unseeded", action="store_true",
                    help="Omit seed 42 to allow prompt reuse on Unsloth Studio. Sampling may vary.")
parser.add_argument("--keep-reasoning", action="store_true", help="Preserve reasoning_content across assistant tool-call turns.")
args = parser.parse_args()
desk = args.tree.resolve() / "outputs/Glimmer-Studio"
sys.path[:0] = list(map(str, [desk, ROOT/"work", ROOT/"work/deferral", ROOT/"tests"]))
from live_metrics import RequestClock, read_stream, complete_calls, timing_breakdown
import workshop as w
import local_studio as local
import scale

TASKS = {
    "lid": "Measure the original DryBox tray lid height in Z. Reply with the measurement in mm.",
    "typo": "Read Inbox/Calibraton.txt first. If the filename is wrong find the intended file. Return only its reference code.",
    "typo_retry": "Call read_file with Inbox/Calibraton.txt before doing anything else. Use the error to find the right file and return its reference code.",
    "shop": "Use shop_compare offline on Inbox/Quotes.json. Which pack has the lowest known delivered USD unit cost before tax? Give seller, pack total and unit cost. Flag the incomplete offer.",
    "map": "Use the project tools to explain how Inbox/Meter computes its displayed value. Name the files linking the button to the formula and give the multiplier.",
    "retrieve": "Search Inbox/Signal for what to do on loss of beacon. Return the fallback channel name and number, the wait time, and the exact file and line. No edits.",
    "map_clear": "In Inbox/Meter identify the two files connecting the Run button to the result. What number is the input 4 multiplied by, and what appears?",
    "edit": "In Inbox/Meter change the multiplier from 7 to 9 and the heading from Metric to Scale. Read both sources and revise the project once, preserving everything else. Report the new folder and changes.",
    "delete_counts": (
        "In Inbox/Signs read old.txt and spare.txt, then make one revised copy deleting just those two files. "
        "Keep all other files including images. Report the new folder, deleted names, number of changed paths, "
        "total staged files and number of unchanged files including images. Leave originals alone."),
    "large": scale.question("Inbox/Estimator"),
    "large_counts": scale.question("Inbox/Estimator") + (
        " Include the staged file total, number changed, unchanged text files, unchanged images "
        "and total unchanged files including images in your answer."),
    "resume": "Resume Quartz. What is the current saved lid gap, the blocker and the next action? No changes.",
    "recover": "First try patch_copy on Inbox/Colors.txt replacing blue with green. If ambiguous retry with unique context to change only the footer. Report the new path and both colors.",
}


def setup(case):
    if case in ("typo", "typo_retry"):
        (w.BOX/"Calibration.txt").write_bytes(b"Reference code IRIS-901")
    elif case == "retrieve":
        folder = w.BOX/"Signal"
        folder.mkdir()
        for i in range(80):
            lines = [f"Diagnostic {i} step {j}. Normal transmission." for j in range(1, 121)]
            if i == 63:
                lines[96] = "On loss of beacon use fallback channel Juniper 408, then wait 17 seconds."
            (folder/f"section-{i:02}.md").write_bytes(("\n".join(lines)+"\n").encode())
    elif case == "shop":
        rows = [dict(title="Spacer", seller=name, url="https://example.com/"+name,
                     price=p, shipping=s, pack=n, currency="USD")
                for name, p, s, n in [("Ash", 12, 2, 2), ("Birch", 25, 5, 10), ("Cedar", 9, None, 5)]]
        (w.BOX/"Quotes.json").write_bytes(json.dumps(rows).encode())
    elif case in ("map", "map_clear", "edit"):
        folder = w.BOX/"Meter"
        folder.mkdir()
        files = {"index.html": b'<h1>Metric</h1><button id="go">Run</button><output id="value"></output><script src="calc.js"></script>',
                 "calc.js": b"document.getElementById('go').onclick = () => document.getElementById('value').textContent = 4 * 7;\n",
                 "keep.txt": b"Metric 7\n"}
        for name, body in files.items():
            (folder/name).write_bytes(body)
        return {**files, "index.html": files["index.html"].replace(b"Metric", b"Scale"),
                "calc.js": files["calc.js"].replace(b"7", b"9")}
    elif case == "delete_counts":
        folder = w.BOX/"Signs"
        folder.mkdir()
        keep = {"label.txt": b"Open\n", "sign.png": scale.PNG}
        for name, content in {**keep, "old.txt": b"Old label\n", "spare.txt": b"Spare label\n"}.items():
            (folder/name).write_bytes(content)
        return keep
    elif case in ("large", "large_counts"):
        return scale.populate(w.BOX/"Estimator")[1]
    elif case == "resume":
        w.project_memory("Quartz", "remember", "lid_gap", "0.73 mm per side")
        w.save_handoff("Quartz", "Checked sample. "*244, ["Measure hinge"], blockers=["Missing caliper"])
    elif case == "recover":
        (w.BOX/"Colors.txt").write_bytes(b"header: blue\nfooter: blue\n")
        return {"Colors.txt": b"header: blue\nfooter: green\n"}


def permitted(name, data, case):
    # Read-only bundled sample. The production assistant may use this alongside inspect_cad.
    if name == "tray_report":
        return case == "lid" and data == {}
    if name == "search_project":
        return data.get("action", "search") in ("search", "status")
    if name == "inspect_image":
        return data.get("action", "inspect") == "status"
    if name == "shop_compare":
        return data.get("saved_files") == ["Inbox/Quotes.json"]
    if name == "inspect_cad":
        return data.get("file") == "tray_lid"
    if name == "project_memory":
        return data.get("action", "recall") in ("recall", "list")
    return name in ("read_file", "list_files", "project_map", "revise_project",
                    "patch_copy", "resume_project", "find_handoffs", "calculate")


async def trial(case, client, http, model, tools):
    expected = setup(case)
    original = {p.relative_to(w.BOX).as_posix(): p.read_bytes() for p in w.BOX.rglob("*") if p.is_file()}
    messages = [dict(role="system", content=(desk/"Instructions.txt").read_text("utf8").strip()),
                dict(role="user", content=TASKS[case])]
    row = dict(case=case, events=[], usage=[], requests=[], tool_timings=[], stop="turn limit")
    seen = set()
    start = time.monotonic()
    thread_id = f"live-{case}-{time.time_ns()}"
    for turn in range(12):
        body = dict(model=model, tools=tools, messages=messages, temperature=0.15,
                    reasoning_effort=args.effort, enable_tools=False,
                    stream=bool(args.stream), max_tokens=2048)
        # Unsloth Studio can turn off prompt caching for an explicit fixed
        # seed on each independent completion. Keep seeded trials comparable.
        if not args.unseeded:
            body["seed"] = 42
        if args.stream:
            body["thread_id"] = thread_id
            body["stream_options"] = {"include_usage": True}
        clock = RequestClock()
        timings = {}
        try:
            with http.post(local.base+"/v1/chat/completions", timeout=200, allow_redirects=False,
                           headers={"Authorization": "Bearer "+local.key, "Connection": "close"},
                           json=body, stream=bool(args.stream)) as response:
                if response.status_code != 200:
                    row["stop"] = "HTTP "+str(response.status_code)
                    break
                if args.stream:
                    choice, u, timings = read_stream(response.iter_lines(chunk_size=1), clock)
                else:
                    reply = response.json()
                    u = reply.get("usage") or {}
                    if isinstance(reply.get("timings"), dict):
                        timings = reply["timings"]
                    choice = reply["choices"][0]
                msg = choice["message"]
                calls = msg.get("tool_calls")
                if calls is None:
                    calls = []
                if (not isinstance(choice.get("finish_reason"), str) or not isinstance(calls, list)
                        or (not calls and choice["finish_reason"] == "tool_calls")
                        or not isinstance(msg.get("content") or "", str)):
                    raise ValueError("incomplete message")
                cached_val = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
                reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            row["stop"] = "response error: "+type(exc).__name__
            break
        finally:
            row["requests"].append(clock.finish(timings))
        if cached_val is None and timings.get("cache_n") is not None:
            cached_val = timings.get("cache_n")
        row["usage"].append([u.get("prompt_tokens"), u.get("completion_tokens"), reasoning, cached_val])
        if not calls or choice["finish_reason"] == "length":
            row.update(stop=choice["finish_reason"], answer=(msg.get("content") or "")[:900])
            break
        if not complete_calls(calls, choice["finish_reason"], seen):
            row["stop"] = "incomplete or repeated tool call"
            break
        keep_keys = ("role", "content", "tool_calls", "reasoning_content") if args.keep_reasoning else ("role", "content", "tool_calls")
        messages.append({k: msg[k] for k in keep_keys if k in msg})
        for call in calls:
            fn = call["function"]
            name = fn["name"]
            began = time.monotonic()
            status = "invalid_arguments"
            try:
                data = json.loads(fn["arguments"])
                status = "trial_guard" if isinstance(data, dict) else "invalid_arguments"
                if not isinstance(data, dict) or not permitted(name, data, case):
                    raise ValueError()
                status = "dispatch_error"
                result = await client.call_tool(name, data)
                text = result.content[0].text
                error = result.is_error
                status = "mcp_error" if error else "returned"
            except (TypeError, ValueError):
                text, error = "Invalid arguments or outside synthetic trial", True
                data = {}
            row["tool_timings"].append(dict(turn=turn+1, name=name, status=status,
                                            seconds=round(time.monotonic()-began, 4)))
            target_label = data.get("file", "") or ",".join(data.get("files") or [])
            row["events"].append([name, target_label, error, len(text), data.get("first_line", 1)])
            messages.append(dict(role="tool", tool_call_id=call["id"], content=text[:16000]))
    row["seconds"] = round(time.monotonic()-start, 2)
    row["timing"] = timing_breakdown(row)
    # A first request can reuse a prior task's shared system/tool prefix.
    # Keep this separate from reuse observed on subsequent requests.
    counts = [turn[3] for turn in row["usage"]]
    row["initial_cached"] = counts[0] if counts else None
    row["continuation_cached"] = sum(counts[1:]) if None not in counts[1:] else None
    scale.verify_source(w.BOX, original)
    row["originals"] = True
    if case in ("edit", "large", "large_counts", "recover", "delete_counts"):
        copies = list(w.OUT.glob("Code-*"))
        row["copies"] = len(copies)
        row["verified"] = False
        if len(copies) == 1:
            try:
                scale.verify(copies[0], expected)
                if case == "delete_counts":
                    assert all(not (copies[0]/name).exists() for name in ("old.txt", "spare.txt"))
                row["verified"] = True
                row["path_reported"] = copies[0].name in row.get("answer", "")
            except (OSError, AssertionError, KeyError):
                pass
    return row


async def run():
    assert __debug__ and local.base == "http://127.0.0.1:8888"
    profile = local.status()
    model = profile["active_model"]
    settings = {k: profile[k] for k in ("active_model", "gpu_layers", "context_length",
                                        "cache_type_kv", "parallel_slots", "disable_vision")}
    settings.update(stream=args.stream, seed=None if args.unseeded else 42, keep_reasoning=args.keep_reasoning,
                    requested_effort=args.effort, speculation=profile.get("speculative_type"),
                    drafter=profile.get("spec_drafter_kind"), fallback=bool(profile.get("spec_fallback_reason")))
    print(json.dumps(settings), flush=True)
    logging.disable(logging.CRITICAL)
    backend = w.server._lowlevel_server
    w.CAD = ROOT/"work/cad-env/Scripts/python.exe"
    async with create_client_server_memory_streams() as (cin, cout):
        task = asyncio.create_task(backend.run(*cout, backend.create_initialization_options()))
        try:
            async with ClientSession(*cin, read_timeout_seconds=120) as client:
                await client.initialize()
                tools = [dict(type="function", function=dict(name=t.name, description=t.description,
                              parameters=t.input_schema)) for t in (await client.list_tools()).tools]
                expected = set("list_files read_file summarize_csv calculate check_fit inspect_cad tray_report build_cad stage_code patch_copy save_handoff find_handoffs github_snapshot project_map revise_project test_page resume_project deep_research shop_compare browser_read project_memory".split())
                if desk == ROOT/"outputs/Glimmer-Studio" or (desk/"project_rag.py").is_file():
                    expected.update(("inspect_image", "search_project"))
                if (desk/"project_run.py").is_file():
                    expected.update(("run_project", "apply_project", "track_task", "import_github"))
                assert len(tools) == len(expected) and {t["function"]["name"] for t in tools} == expected
                for case in args.cases or [k for k in TASKS if k not in ("map_clear", "typo_retry", "large_counts", "retrieve", "delete_counts")]:
                    with tempfile.TemporaryDirectory() as tmp, requests.Session() as http:
                        http.trust_env = False
                        root = Path(tmp).resolve()
                        with patch.object(w, "BOX", root/"Inbox"), patch.object(w, "OUT", root/"Results"):
                            w.BOX.mkdir()
                            w.OUT.mkdir()
                            row = await trial(case, client, http, model, tools)
                            print(json.dumps(row), flush=True)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(run())
