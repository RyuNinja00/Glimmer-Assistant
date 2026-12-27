"""Pair fresh and retained learning on the same hard tasks with a local Unsloth Studio model.

--live runs real tools and model-written programs as the current user. Use a disposable account.
--compare A B checks two finished runs for matching tasks and settings before comparing builds.
"""
import argparse
import asyncio
from contextlib import redirect_stdout
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import random
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_hard as hard

ARMS = ("fresh", "retained")
PROFILE = ("active_model", "context_length", "gpu_layers", "cache_type_kv", "speculative_type", "n_batch", "n_ubatch")


def schedule(cases, rounds, seed):
    # Counterbalance which arm sees a prompt first. Never share a learning file across arms.
    rng = random.Random(seed)
    for index in range(rounds):
        for case in rng.sample(cases, len(cases)):
            for arm in (ARMS if (index + cases.index(case)) % 2 == 0 else ARMS[::-1]):
                yield index, case, arm


def index_rows(report):
    protocol = report["protocol"]
    cases = protocol["cases"]
    rounds = protocol["rounds"]
    if not cases or len(set(cases)) != len(cases) or rounds < 1:
        raise ValueError("Empty or duplicated cases or invalid round count")
    expected = list(schedule(cases, rounds, protocol["seed"]))
    observed = [(r["attempt"], r["case"], r["arm"]) for r in report["rows"]]
    if expected != observed or any(type(r["passed"]) is not bool for r in report["rows"]):
        raise ValueError("Missing, duplicate, out-of-order or invalid results. Compare only completed pairs.")
    return {arm: {(r["attempt"], r["case"]): r for r in report["rows"] if r["arm"] == arm} for arm in ARMS}


def paired(a, b, first, second):
    if not a or a.keys() != b.keys():
        raise ValueError("Different task and round sets")
    wins = [key for key in a if b[key]["passed"] and not a[key]["passed"]]
    losses = [key for key in a if a[key]["passed"] and not b[key]["passed"]]
    both = [key for key in a if a[key]["passed"] and b[key]["passed"]]
    for label, rows in ((first, a), (second, b)):
        hard.summarize(list(rows.values()), label)
        print("  Tool errors", sum(r["errors"] for r in rows.values()), "HTTP stops",
              sum(str(r["stop"]).startswith("HTTP") for r in rows.values()))
    print(f"{second} gained {len(wins)}, lost {len(losses)}, both passed {len(both)}, both failed {len(a)-len(wins)-len(losses)-len(both)}")
    for title, keys in (("Gains", wins), ("Losses", losses)):
        if keys:
            print(title, ", ".join(f"{case} (round {i+1})" for i, case in keys))
    if both:
        for field in ("calls", "seconds"):
            delta = sum(b[key][field]-a[key][field] for key in both)/len(both)
            print(f"  Mean change on common passes {delta:+.2f} {field}")
    return len(wins), len(losses)


def summarize(report):
    rows = index_rows(report)
    print("All rounds, including the first exposure")
    paired(rows["fresh"], rows["retained"], *ARMS)
    if report["protocol"]["rounds"] > 1:
        print("Repeat exposures only")
        paired(*({key: r for key, r in rows[arm].items() if key[0] > 0} for arm in ARMS), *ARMS)
    print("Repeated tasks are correlated. Percent ranges are descriptive. Check new problems separately.")


def compare(left, right):
    if left["protocol"] != right["protocol"]:
        raise ValueError("The tasks, graders, prompt, settings or protocol differ. Repeat with matched conditions.")
    a, b = index_rows(left), index_rows(right)
    for arm in ARMS:
        print(arm, "A", left["build"], "B", right["build"])
        paired(a[arm], b[arm], "A", "B")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


async def run(args, dest):
    import local_studio as local
    transfer = None
    documented = getattr(args, "documented_transfer", False)
    if getattr(args, "transfer", False) or documented:
        import transfer_cases as transfer
        if args.rounds != 3:
            raise ValueError("The changing-rule challenge uses three rounds")
    cases = list(transfer.FAMILIES) if transfer else args.cases or list(hard.TASKS)
    if not __debug__ or len(set(cases)) != len(cases) or args.rounds < 1:
        raise ValueError("Use unique cases and at least one round, without -O")
    missing = [c for c in cases if not transfer and not hard.available(c)]
    if missing:
        raise ValueError("Missing prerequisites for "+", ".join(missing)+". Run from the installed folder.")
    status = local.status

    def profile():
        current = status()
        if not current.get("active_model"):
            raise ValueError("Load a local model in Unsloth Studio first")
        return {k: current.get(k) for k in PROFILE}

    model = profile()
    protocol = dict(cases=cases, rounds=args.rounds, seed=args.seed, profile=model,
                    prompt=sha(hard.DESK/"Instructions.txt"), grader=sha(hard.__file__), driver=sha(__file__),
                    calls=sha(Path(hard.__file__).with_name("live_metrics.py")),
                    effort=args.effort, temperature=args.temperature, turns=30, max_tokens=4096)
    if transfer:
        protocol["transfer"] = sha(transfer.__file__)
        protocol["documented_transfer"] = documented
    report = dict(protocol=protocol, build=sha(hard.ROOT/"SHA256SUMS"), rows=[])
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("x", encoding="utf8") as f:
        json.dump(report, f)
    print(f"Saving results to {dest}", flush=True)

    def matched():
        if profile() != model:
            raise ValueError("Unsloth Studio model or settings changed. Trial incomplete.")
        return model

    total = len(cases)*args.rounds*2
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root = Path(temp).resolve()
        # All ephemeral state, including project Python environments, is outside the installation.
        # An explicit live trial uses its own learning file even when daily learning is off.
        for n, (i, case, arm) in enumerate(schedule(cases, args.rounds, args.seed), 1):
            learn = root/("retained" if arm == "retained" else f"fresh-{n}")
            learn.mkdir(exist_ok=True)
            for cache in (hard.learning._recent, hard.learning._shown, hard.learning._ready):
                cache.clear()
            out = root/f"task-{n}.jsonl"
            opts = argparse.Namespace(repeat=1, turns=30, max_tokens=4096, temperature=args.temperature,
                                      effort=args.effort, out=str(out))
            print(f"[{n}/{total}] round {i+1} {case} {arm}", flush=True)
            variants = {case: transfer.variant(case, i, args.seed, documented)} if transfer else {}
            with (patch.dict(hard.TASKS, variants),
                  patch.object(hard, "LEARN", learn), patch.object(hard.learning, "SETTINGS", root/"settings.json"),
                  patch.object(hard.w.project_run, "WORK", root/arm/"work"), patch.object(local, "status", matched),
                  redirect_stdout(io.StringIO())):
                await hard.live(opts, [case])
            matched()
            row = json.loads(out.read_text("utf8"))
            if row["case"] != case:
                raise ValueError("Wrong case returned")
            # Never export chat text, tool arguments, code, failure excerpts, local API keys or learned data.
            keep = {k: row[k] for k in ("case", "passed", "calls", "errors", "seconds", "stop", "peak_prompt")}
            report["rows"].append(dict(keep, attempt=i, arm=arm))
            print("  PASS" if row["passed"] else "  FAIL", row["seconds"], "seconds", row["calls"], "calls", row["stop"], flush=True)
            # Use a sibling for the final replace so it is atomic across drive letters too.
            stage = dest.with_suffix(dest.suffix+".partial")
            stage.write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
            stage.replace(dest)
    summarize(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--compare", nargs=2, type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=417)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--cases", choices=list(hard.TASKS), nargs="+")
    selection.add_argument("--transfer", action="store_true", help="Two extra task families with changing rules over three rounds")
    selection.add_argument("--documented-transfer", action="store_true",
                           help="Same changing rules and graders, with the test command stated in CURRENT.md")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--temperature", type=float, default=0.15)
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    if args.compare:
        compare(*(json.loads(p.read_bytes()) for p in args.compare))
    else:
        default = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))/"GlimmerTrials"/time.strftime("trial-%Y%m%d-%H%M%S.json")
        asyncio.run(run(args, args.out or default))


if __name__ == "__main__":
    main()
