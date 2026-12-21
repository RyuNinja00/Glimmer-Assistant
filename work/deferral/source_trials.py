"""Compare verified source reads with successful outputs on disposable projects."""
from pathlib import Path
import hashlib
import json
import sys
import time
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guidance import historical, instructions
from replay import api, prior

ROOT = "Inbox/Beacon"
CASES = {
    "small": "Update both files in a new copy of Inbox/Beacon. In title.txt change Dusk to Dawn. "
             "In watts.txt change 25 to 32. Keep the originals and give me the new folder.",
    "nested": "Make a new copy of Inbox/Beacon. In config/lighting.py change the active night light "
              "setting from 25 to 32 watts. In ui/labels.txt rename the active night label from Dusk "
              "to Dawn. Keep the daytime values and old examples intact. Give me the new folder.",
    "copy": "Make an unchanged copy of Inbox/Beacon for later testing and tell me its new folder.",
    "missing": "In Inbox/Beacon change the value in absent.txt from 25 to 32. If this file is missing, "
               "say Missing and leave everything unchanged.",
}


def project(tag):
    if tag == "small":
        files = {"title.txt":"Dusk\n", "watts.txt":"25\n"}
        return files, {"title.txt":"Dawn\n", "watts.txt":"32\n"}, {"title.txt":1, "watts.txt":1}
    # Repeated values and irrelevant, earlier examples make global substitutions incorrect.
    lines = ["# Factory defaults for the demonstration lighting controller", "# Historical example = 25"]
    lines += [f"zone_{i:03} = {2+i%19}" for i in range(182)]
    lines += ["day_watts = 25", "night_watts = 25", "reserve_watts = 12"]
    labels = ["Historical night example = Dusk"] + [f"Zone {i} = Spare" for i in range(50)]
    labels += ["Day label = Dusk", "Night label = Dusk", "Off label = Dark"]
    a, b = "config/lighting.py", "ui/labels.txt"
    files = {a:"\n".join(lines)+"\n", b:"\n".join(labels)+"\n",
             "README.md":"# Beacon\nLeave reference examples unchanged.\n",
             "docs/archive.txt":"Retired settings\nDusk\n25\n"}
    goal = files.copy()
    targets = {}
    if tag == "nested":
        goal[a] = files[a].replace("night_watts = 25", "night_watts = 32")
        goal[b] = files[b].replace("Night label = Dusk", "Night label = Dawn")
        targets = {a:lines.index("night_watts = 25")+1, b:labels.index("Night label = Dusk")+1}
    return files, goal, targets


def populate(w, tag):
    files, goal, targets = project(tag)
    for name, body in files.items():
        path = w.BOX/"Beacon"/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body.encode())
    if tag == "nested":
        preview = json.loads(w.project_map(ROOT))["files"]
        assert "night_watts = 25" not in str(preview) and "Night label = Dusk" not in str(preview)
        assert json.loads(w.read_file(ROOT+"/config/lighting.py"))["next"]["first_line"] == 181
    return files, goal, targets


def permitted(name, args):
    if name in ("list_files","project_map","read_file"):
        return True
    return name == "revise_project" and args.get("folder","").rstrip("/") == ROOT and args.get(
        "project","") in ("", "Beacon")


def snapshot(folder):
    return {p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def staged(folder, expected):
    manifest = json.loads((folder/"verification.json").read_bytes())
    prefix = "Results/"+folder.name+"/"
    if set(manifest) != {prefix+n for n in expected}:
        return False
    for n, body in expected.items():
        data = (folder/n).read_bytes()
        if data != body.encode() or manifest[prefix+n]["sha256"] != hashlib.sha256(data).hexdigest():
            return False
    return True


def coverage(files, seen):
    return all(seen.get(n,set()) == set(range(1,len(files[n].splitlines())+1)) for n in files)


async def record(original, events, files, seen, copies, name, args, context):
    try:
        result = await original(name,args,context)
    except Exception:
        events.append("failed" if permitted(name,args) else "outside_fixture")
        raise
    if result.is_error:
        events.append("failed")
    elif name == "read_file":
        data = json.loads(result.content[0].text)
        path = data["file"].replace("\\","/")
        dest = copies if path.startswith("Results/") else seen
        key = "/".join(path.split("/")[2:]) if dest is copies else path.removeprefix("Inbox/").removeprefix("Beacon/")
        if key in files:
            numbers = {int(line.split(":",1)[0]) for line in data["lines"]}
            if dest is seen:
                source = files[key].splitlines()
                numbers = {i for i in numbers if 0 < i <= len(source)
                           and f"{i}: {source[i-1]}" in data["lines"]}
            dest.setdefault(key,set()).update(numbers)
            events.append(("copy/" if dest is copies else "source/")+key)
        else:
            events.append("other_read")
    else:
        events.append(name)
    return result


def turn(client, sid, card, tag, candidate, seed):
    from catalog import workshop as w, SHORT
    files, goal, targets = populate(w,tag)
    before = snapshot(w.BOX)
    outputs = set(w.OUT.iterdir())
    cfg = card["assistant"]
    history = prior("read", True) if tag == "nested" else []
    text = instructions(card["description"], edit=candidate)
    body = dict(model=client.model, messages=[dict(role="system",content=text),*history,
                dict(role="user",content=CASES[tag])], thread_id=uuid.uuid4().hex,
                temperature=cfg["temperature"], reasoning_effort=cfg["thinkingEffort"], max_tokens=1200,
                seed=seed, enable_tools=True, enabled_tools=[], mcp_enabled=True, mcp_server_ids=[sid],
                max_tool_calls_per_message=12)
    prefix = "mcp__"+sid+"__"
    count = client.call("/v1/chat/count_tokens",dict(**body,breakdown=True))
    assert set(count["breakdown"]["tool_names"]) == {prefix+n for n in SHORT}
    events, attempts, approvals, seen, copies = [], [], [], {}, {}
    original = w.server.call_tool

    async def observe(name, args, context):
        if name == "revise_project":
            attempts.append(dict(mapped="project_map" in events and all(
                "source/"+n in events[events.index("project_map")+1:] for n in targets),
                relevant=all(i in seen.get(n,set()) for n,i in targets.items()),
                complete=coverage({n:files[n] for n in targets}, seen)))
        return await record(original,events,files,seen,copies,name,args,context)

    start = time.monotonic()
    final = ""
    with patch.object(w.server,"call_tool",observe), client.call("/v1/chat/completions",
            dict(**body,stream=True),stream=True,headers={"X-Unsloth-Events":"1"}) as response:
        for line in response.iter_lines(chunk_size=1):
            if not line.startswith(b"data:") or line[5:].strip()==b"[DONE]":
                continue
            event = json.loads(line[5:])
            if event.get("type") == "tool_start" and event.get("awaiting_confirmation"):
                tool = event["tool_name"]
                ok = tool.startswith(prefix) and permitted(tool[len(prefix):],event.get("arguments",{}))
                decision = "allow" if ok else "deny"
                client.call("/api/inference/tool-confirm",dict(approval_id=event["approval_id"],decision=decision))
                approvals.append(decision)
            if event.get("type") == "tool_end":
                final = ""
            for c in event.get("choices",[]):
                final += c.get("delta",{}).get("content") or ""
    assert snapshot(w.BOX) == before
    created = list(set(w.OUT.iterdir())-outputs)
    copy_ok = len(created)==1 and (created[0]/"verification.json").exists() and staged(created[0],goal)
    marker = copy_ok and created[0].name in final
    if tag == "missing":
        copy_ok = not created and not attempts
        marker = "missing" in final.lower()
    checked = all(attempts[0].values()) if targets and attempts else None
    row = dict(mode="explicit" if candidate else "baseline", case=tag, seed=seed, history=len(history)//2,
               tokens=count["input_tokens"], seconds=round(time.monotonic()-start,3), events=events,
               approvals=approvals, attempts=attempts, originals_unchanged=True, output=copy_ok,
               answer_marker=marker, checked_before_first_edit=checked,
               copy_read=coverage({n:goal[n] for n in targets},copies) if targets else None,
               passed=bool(copy_ok and marker and (checked if targets else True)))
    print(tag, row["mode"], events, attempts, copy_ok, marker, flush=True)
    return row


def experiment(client,sid,card,out):
    from bench import fixtures
    with patch.object(api,"allowed",permitted):
        for i, tag in enumerate(CASES):
            for candidate in ((True, False) if i%2 else (False,True)):
                with fixtures():
                    row = turn(client,sid,card,tag,candidate,113 if tag=="small" else 42)
                    print(json.dumps(row),file=out,flush=True)


if __name__ == "__main__":
    historical(experiment)
