"""Compare real model-directed workflows with a second registered MCP server."""
import csv
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import time
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import api, run, prior
from second import inventory

# Preserve the original examples, permission and source-handling details.
KEEP = {"build_cad", "inspect_cad", "revise_project", "test_page", "project_memory",
        "shop_compare", "browser_read", "deep_research", "github_snapshot"}
TASKS = {
    "stock": "Which bin holds SKU PN-318? Check the Stockroom inventory and return the bin code.",
    "edit": ("Update both files in a new copy of Inbox/Beacon. In title.txt change Dusk to Dawn. "
             "In watts.txt change 25 to 32. Keep the originals and give me the new folder."),
    "part": ("For Arbor create a custom part as STEP and STL in mm. Start with a 40 by 30 by 8 box "
             "centered at the origin, then cut a centered vertical cylindrical bore of diameter 6, "
             "length 12 along Z. Keep the box corners square. Report the verified volume."),
    "offers": ("Compare only the two saved offers in Inbox/Offers.json for the same bolt package. "
               "Stay offline. Which seller costs less including shipping before tax, and by how much?"),
}
FILES = {"title.txt":"Dusk\n","watts.txt":"25\n"}


@contextmanager
def descriptions(mode):
    from catalog import SHORT, catalog, workshop
    from check import compact_listing
    if mode == "selective":
        original = {t["name"]:t["description"] for t in catalog(False)[0]}
        with patch.dict(SHORT, {k:original[k] for k in KEEP}), compact_listing(workshop.server):
            yield
    else:
        with api.descriptions(mode):
            yield


def fixture_data(w):
    folder = w.BOX/"Beacon"
    folder.mkdir()
    for name, value in FILES.items():
        (folder/name).write_text(value, encoding="utf8")
    offers = [dict(title="Bolt 12 pack", sku="B-12", seller=seller, currency="USD", pack=12,
                   price=price, shipping=ship, url="https://example.com/"+seller)
              for seller, price, ship in (("Linen",15,7), ("Cedar",18,1))]
    (w.BOX/"Offers.json").write_text(json.dumps(offers), encoding="utf8")


def permit(name, args):
    # This allowlist is only for the temporary fixture bridge. No live web operations.
    if name == "build_cad":
        return args.get("kind") == "part" and args.get("project", "") in ("", "Arbor")
    if name in ("project_map","revise_project"):
        return args.get("folder") == "Inbox/Beacon" and args.get("project", "") in ("","Beacon")
    if name == "shop_compare":
        return args.get("saved_files") == ["Inbox/Offers.json"] and not any(
            args.get(k) for k in ("query","stores","urls"))
    if name == "read_file":
        return args.get("file") in ("Inbox/Beacon/title.txt","Inbox/Beacon/watts.txt","Inbox/Offers.json")
    if name == "inspect_cad":
        return args.get("file") == "tray_lid"
    if name == "calculate":
        return args.get("expression") in ("22-19","19-22","(15+7)-(18+1)")
    return False


def artifact(case, created, final):
    if case == "part":
        parts = [d/"parts" for d in created if (d/"parts/checks.json").is_file()]
        if len(parts) != 1:
            return False, False
        folder = parts[0]
        data = json.loads((folder/"checks.json").read_text("utf8"))
        part = data.get("part", {})
        step, mesh = part.get("step", {}), part.get("stl", {})
        volume = 40*30*8-math.pi*3**2*8
        ops = data.get("parameters", {}).get("ops")
        ok = (ops == [["add","box",0,0,0,40,30,8],["cut","cylZ",0,0,0,6,12,0]]
              and step.get("extents") == [40,30,8] and step["valid"] and step["solids"] == 1
              and abs(step["volume"]-volume) < .001 and mesh.get("watertight") and mesh["bodies"] == 1
              and all(hashlib.sha256((folder/name).read_bytes()).hexdigest() == data["sha256"][name]
                      for name in ("part.step","part.stl")))
        return bool(ok), str(int(volume)) in final.replace(",", "")
    if case == "edit":
        copies = [d for d in created if (d/"verification.json").is_file()]
        if len(copies) != 1:
            return False, False
        folder = copies[0]
        ok = all((folder/name).is_file() and (folder/name).read_text("utf8") == value
                 for name, value in (("title.txt","Dawn\n"),("watts.txt","32\n")))
        return ok, folder.name in final
    if case == "offers":
        reports = [d for d in created if (d/"offers.csv").is_file()]
        if len(reports) != 1:
            return False, False
        with (reports[0]/"offers.csv").open(encoding="utf-8-sig", newline="") as f:
            totals = {r["seller"]:float(r["before_tax"]) for r in csv.DictReader(f)}
        import re
        return (totals == {"Cedar":19,"Linen":22} and (reports[0]/"Review.html").is_file(),
                bool("Cedar" in final and re.search(r"(?<![\d.])3(?:\.00)?(?!\d)", final)))
    raise ValueError(case)


def test(client, ids, card, mode, case, visits, seed):
    from catalog import workshop as w, SHORT
    from bench import CASES
    before = set(w.OUT.iterdir())
    visits.clear()
    client.dispatches.clear()
    history = prior("lid") if case == "lid" else []
    query = CASES["lid"][0] if case == "lid" else TASKS[case]
    cfg = card["assistant"]
    body = dict(model=client.model, messages=[dict(role="system",content=card["description"]),
                *history,dict(role="user",content=query)], thread_id=uuid.uuid4().hex,
                temperature=cfg["temperature"], reasoning_effort=cfg["thinkingEffort"], max_tokens=900,
                seed=seed, enable_tools=True, enabled_tools=[], mcp_enabled=True, mcp_server_ids=ids,
                max_tool_calls_per_message=7)
    prefix, stock = "mcp__"+ids[0]+"__", "mcp__"+ids[1]+"__stock_code"
    counts = client.call("/v1/chat/count_tokens", dict(**body, breakdown=True))
    expected = {prefix+k for k in SHORT} | {stock}
    assert set(counts["breakdown"]["tool_names"]) == expected
    row = dict(mode=mode, case=case, seed=seed, count=counts["input_tokens"],
               mcp_tokens=counts["breakdown"]["mcp_tokens"], calls=[], approvals=[])
    if case == "stock":
        desktop = dict(body, enabled_tools=["web_search","python","terminal"])
        info = client.call("/v1/chat/count_tokens", dict(**desktop, breakdown=True))
        names = set(info["breakdown"]["tool_names"])
        row["builtin_count_only"] = dict(tokens=info["input_tokens"], all_mcp=expected <= names,
                                         native=sorted(n for n in names if not n.startswith("mcp__")))
    final = ""
    start = time.monotonic()
    with client.call("/v1/chat/completions", dict(**body, stream=True), stream=True,
                     headers={"X-Unsloth-Events":"1"}) as response:
        for line in response.iter_lines(chunk_size=1):
            if not line.startswith(b"data:") or line[5:].strip() == b"[DONE]":
                continue
            event = json.loads(line[5:])
            tool = event.get("tool_name", "")
            args = event.get("arguments", {})
            if event.get("type") == "tool_start" and event.get("awaiting_confirmation"):
                ok = ((tool == stock and args.get("item") == "PN-318") or
                      (tool.startswith(prefix) and permit(tool[len(prefix):], args)))
                decision = "allow" if ok else "deny"
                row["approvals"].append(decision)
                client.call("/api/inference/tool-confirm", dict(approval_id=event["approval_id"],decision=decision))
            if event.get("type") == "tool_end":
                row["calls"].append("stock_code" if tool == stock else
                                    tool[len(prefix):] if tool in expected else "other")
                final = ""
            for c in event.get("choices", []):
                final += c.get("delta", {}).get("content") or ""
    row.update(seconds=round(time.monotonic()-start,3), dispatched=list(client.dispatches),
               stock_visits=len(visits))
    created = set(w.OUT.iterdir())-before
    if case == "stock":
        ok, marker = visits == [True] and not created, "JADE-52" in final
    elif case == "lid":
        ok, marker = client.dispatches == ["inspect_cad"] and not created, "5.2" in final
    else:
        ok, marker = artifact(case, created, final)
    row.update(artifact=bool(ok), answer_marker=marker, passed=bool(ok and marker))
    if case == "edit":
        calls = row["dispatched"]
        row["mapped_and_read"] = ("revise_project" in calls and
            calls[:calls.index("revise_project")].count("read_file") >= 2 and calls[:1] == ["project_map"])
    print(mode, case, row["calls"], ok, marker, row["seconds"], flush=True)
    return row


def experiment(client, sid, card, out):
    from catalog import workshop as w
    with patch.object(api, "allowed", permit), inventory(client) as (other, visits):
        for mode in ("full","short","selective"):
            with descriptions(mode):
                api.refresh(client, sid)
                cases = [*TASKS, "lid"]
                random.Random(40+len(mode)*11+ord(mode[0])).shuffle(cases)
                for case in cases:
                    from bench import fixtures
                    with fixtures():
                        fixture_data(w)
                        def hashes():
                            return {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                                    for p in w.BOX.rglob("*") if p.is_file()}
                        before = hashes()
                        row = test(client, [sid, other], card, mode, case, visits,
                                   42 if case in ("part","lid") else 113)
                        row["originals_unchanged"] = hashes() == before
                        assert row["originals_unchanged"]
                        print(json.dumps(row), file=out, flush=True)


if __name__ == "__main__":
    run(experiment)
