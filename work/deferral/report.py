"""Summarize matched trials and retain per-case evidence, including failures."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bench import CASES, MODES
from catalog import BACKEND, DESK, SEARCH, catalog, compact


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(rows):
    if not rows:
        raise ValueError("Empty sample")
    first = [r["steps"][0] for r in rows]
    return {
        "n": len(rows),
        "passed": sum(r["passed"] for r in rows),
        "verified_operations": sum(r.get("verified", False) for r in rows),
        "search_calls": sum(r["calls"].count(SEARCH) for r in rows),
        "first_prompt_median": median(s["prompt_n"] + s["cache_n"] for s in first),
        "first_cached_median": median(s["cache_n"] for s in first),
        "first_processing_ms_median": round(median(s["prompt_ms"] for s in first), 2),
        "processed_tokens_all_passes": sum(s["prompt_n"] for r in rows for s in r["steps"]),
        "generated_tokens_all_passes": sum(s["predicted_n"] for r in rows for s in r["steps"]),
        "wall_seconds_median": round(median(r["seconds"] for r in rows), 3),
        "wall_seconds_sum": round(sum(r["seconds"] for r in rows), 3),
    }


def matched(rows):
    if not rows or len({(r["context"], r["layers"], r["warm"]) for r in rows}) != 1:
        raise ValueError("Use one context, layer count and cache mode per run")
    cases = Counter(r["case"] for r in rows if r["mode"] == "full")
    if not cases or min(cases.values()) != 1 or max(cases.values()) != 1:
        raise ValueError("Missing or repeated baseline")
    result = {}
    for mode in MODES:
        sample = [r for r in rows if r["mode"] == mode]
        if Counter(r["case"] for r in sample) != cases:
            raise ValueError("Incomplete or unmatched run: " + mode)
        for r in sample:
            expected = CASES[r["case"]][1]
            if r["passed"] and expected:
                if not r.get("verified") or [n for n in r["calls"] if n != SEARCH] != [expected]:
                    raise ValueError("Claimed pass without verified operation")
            if r["passed"] and not expected and r["calls"]:
                raise ValueError("Unexpected tool on plain text control")
        result[mode] = summarize(sample)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--ranks", type=Path, required=True)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    results = []
    for path in a.runs:
        rows = [json.loads(line) for line in path.read_text("utf8").splitlines()]
        stats = matched(rows)
        print(path.name, json.dumps(stats, indent=2))
        results.append(dict(summary=stats, trials=rows))

    if a.output:
        source = {p.name:sha(p) for p in sorted(HERE.glob("*.py"))}
        source.update({"Instructions.txt":sha(DESK/"Instructions.txt"),
                       "Unsloth Studio tools.py":sha(BACKEND/"core/inference/tools.py")})
        for short in (False, True):
            data = compact(catalog(short)[1]).encode()
            source["short_specs" if short else "original_specs"] = hashlib.sha256(data).hexdigest()
        report = dict(scope="Synthetic fresh chats, separate local llama.cpp server, direct Workshop functions.",
                      sha256=source, cases=CASES, ranks=json.loads(a.ranks.read_text("utf8")), runs=results)
        with a.output.open("x", encoding="utf8", newline="\n") as f:
            json.dump(report, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
