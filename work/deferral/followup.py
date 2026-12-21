"""Validate and summarize the registered and long-history trials, retaining failures."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from report import sha, summarize, BACKEND, DESK, SEARCH, CASES


def read(path):
    return [json.loads(line) for line in path.read_text("utf8").splitlines()]


def registered(rows):
    cases = ["recall", "multi", "read", "plain"]
    modes = ["full", "short", "conditional"]
    design = [(i+1, m, j, tag) for i in range(3) for m in modes[::(-1 if i%2 else 1)]
              for j, tag in enumerate(cases)]
    if [(r["repeat"], r["mode"], r["history"], r["case"]) for r in rows] != design:
        raise ValueError("Missing, reordered or unmatched API turns")
    for r in rows:
        expected = {"multi":["summarize_csv","tray_report"], "recall":["project_memory"],
                    "read":["read_file"], "plain":[]}[r["case"]]
        if r["verified"] and sorted(r["calls"]) != expected or r["passed"] != (r["verified"] and r["exact"]):
            raise ValueError("Unexpected pass")
    stats = {}
    for mode in modes:
        batch = [r for r in rows if r["mode"] == mode]
        stats[mode] = {k:sum(r[k] for r in batch) for k in ("verified","contains","passed","final_exact")}
        stats[mode].update({k:round(median(r[k] for r in batch), 3) for k in (
            "mcp_tokens","count","prompt","cached","first_delta","first_text","seconds")})
        stats[mode]["median_four_turn_seconds"] = round(median(
            sum(r["seconds"] for r in batch if r["repeat"] == i) for i in (1,2,3)), 3)
        stats[mode]["confirmations"] = dict(Counter(x for r in batch for x in r["confirmations"]))
    return stats


def history(rows):
    stats = {}
    if len(rows) != 35:
        raise ValueError("Incomplete comparison")
    for mode in ("full","early","fixed","revised","short"):
        batch = [r for r in rows if r["mode"] == mode]
        if [r["case"] for r in batch] != ["recall","read","csv","math","slots","lid","plain"]:
            raise ValueError("Unmatched tasks")
        if any(r["listed"] != batch[0]["listed"] for r in batch):
            raise ValueError("Changed initial listing")
        for r in batch:
            tool = CASES[r["case"]][1]
            if r["passed"] and ([n for n in r["calls"] if n != SEARCH] != ([tool] if tool else [])
                                or tool and not r.get("verified")):
                raise ValueError("Unexpected pass")
        stats[mode] = summarize(batch)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("api", type=Path)
    parser.add_argument("long", type=Path)
    parser.add_argument("supplement", type=Path)
    parser.add_argument("short", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    api = read(args.api)
    supplement = read(args.supplement)
    if [(r["mode"],r["case"]) for r in supplement] != [
            (mode,tag) for mode in ("full","revised") for tag in ("deny","recall","slots","lid")]:
        raise ValueError("Missing supplemental permission or CAD check")
    for r in supplement:
        if r["case"] == "deny" and r["verified"] and (r["dispatches"] or r["confirmations"] != ["deny"]):
            raise ValueError("Denied request unexpectedly dispatched")
    probes, *long = read(args.long)
    long.extend(read(args.short))
    source = {p.name:sha(p) for p in sorted(HERE.glob("*.py"))}
    source.update({p.name:sha(p) for p in (DESK/"Instructions.txt", DESK/"defaults.json",
                   DESK/"workshop.py", DESK/"bridge.py", BACKEND/"core/inference/tools.py",
                   BACKEND/"routes/inference.py")})
    summary = dict(registered=registered(api), history=history(long))
    for key in ("ranks", "fresh"):
        summary[key] = {mode:dict(first=sum(r[mode] == 1 for r in probes[key]),
                                   top_five=sum(bool(r[mode]) for r in probes[key]))
                        for mode in ("full", "short", "revised")}
    print(json.dumps(summary, indent=2))
    if args.output:
        result = dict(scope="Temporary Unsloth Studio API and separate llama.cpp history trials. "
                      "See docs/TOOL-VALIDATION.md for design, scoring, units and limitations.",
                      sha256=source, summary=summary, registered=api, history=long,
                      supplement=supplement, **probes)
        with args.output.open("x", encoding="utf8", newline="\n") as f:
            json.dump(result, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
