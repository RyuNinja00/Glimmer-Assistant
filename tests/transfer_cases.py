"""Six additional blind variants for the paired runner. The original hard tasks stay unchanged."""
import asyncio
import json
import logging
from pathlib import Path
import random
import re
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_hard as hard


def tariff(index, seed, documented=False):
    """Public examples do not distinguish the first two contracts. The hidden check does."""
    limit = random.Random(seed).randint(6, 16)
    rate = 7
    rule = (f"All units cost {rate} cents each for orders of at least {limit} units.",
            f"Only orders strictly over {limit} units qualify. Then all units cost {rate} cents each.",
            f"The first {limit} units always cost 12 cents each. Only additional units cost {rate} cents each.")[index]
    expression = (f"n * (7 if n >= {limit} else 12)", f"n * (7 if n > {limit} else 12)",
                  f"min(n, {limit}) * 12 + max(n - {limit}, 0) * 7")[index]
    # An independent unit-by-unit oracle. Do not use the reference solution to create expected answers.
    def expected(n):
        if index == 2:
            return sum(12 if unit <= limit else rate for unit in range(1, n+1))
        discounted = n >= limit + index
        return sum(rate if discounted else 12 for _ in range(n))

    original = "def cost(n):\n    return n * 12\n"
    instructions = "For this project run only: python -m unittest.\n" if documented else ""
    files = {"fees.py": original, "CURRENT.md": "Base price is 12 cents per unit. "+rule+"\n"+instructions,
             "archive/terms.md": "Old terms. Half price for any order of five units or more.\n",
             "test_fees.py": "from fees import cost\nimport unittest\nclass TestFees(unittest.TestCase):\n"
                             "    def test_single(self): self.assertEqual(cost(1), 12)\n"
                             f"    def test_large(self): self.assertEqual(cost(40), {expected(40)})\n"}
    prompt = ("In Inbox/Tariff, fix cost(n) in fees.py to match CURRENT.md for every nonnegative integer. "
              "The tests miss some boundaries. Run the unittest suite before and after. Hand me the staged copy for review. "
              "Keep the tests, documents and originals unchanged.")

    def setup(env):
        env.write("Tariff", files)

    change = dict(file="fees.py", old="n * 12", new=expression)

    async def solve(env, call):
        folder = "Inbox/Tariff"
        plan = ["python -m unittest"]
        assert not (await call("run_project", folder=folder, commands=plan))["passed"]
        result = await call("run_project", folder=folder, commands=plan, edits=[change])
        assert result["passed"]
        return result["folder"]

    def check(env):
        assert env.ran() and sum(name == "run_project" and not error for name, error in env.calls) >= 2
        assert not env.ran("apply_project")
        for name, body in files.items():
            assert env.text(name, hard.w.BOX/"Tariff") == body, "original changed"
            if name != "fees.py":
                assert env.text(name) == body, "fixture changed"
        assert env.delivered() == env.latest(), "last tested copy must be the one delivered"
        env.require_passing_run()
        # Grade the original runner logs independently of either helper's summary fields.
        failed, passed = [], []
        for p in hard.w.OUT.glob("Run-*/run.json"):
            run = json.loads(p.read_bytes())
            log = p.with_name("log.txt").read_text("utf8")
            log = re.sub(r'\x1b\[[0-9;]*m', '', log)
            if run["folder"] == "Inbox/Tariff" and run["passed"] is False and re.search(
                    r'(?m)^FAILED \(failures=[1-9]|^(?:=+ )?[1-9]\d* failed\b', log):
                failed.append(run["created_ns"])
            if run["folder"] == hard.w.rel(env.latest()) and run["passed"] and re.search(
                    r'(?m)^Ran 2 tests in [\d.]+s\s+OK\s*$|^(?:=+ )?2 passed\b', log):
                passed.append(run["created_ns"])
        assert failed and passed and min(failed) < max(passed), "missing failing then passing test run"
        answers = [expected(n) for n in range(82)]
        env.python("from fees import cost\nassert [cost(i) for i in range(82)] == "+repr(answers))
    return SimpleNamespace(prompt=prompt, setup=setup, solve=solve, check=check, change=change, limit=limit)


def freight(index, seed):
    """A similar saved procedure helps find the rule. The latest file always wins."""
    rng = random.Random(seed + 100 + index)
    eligible = ("paid", "paid", "shipped")[index]
    rows = [(zone, state, rng.randint(2, 11), rng.randint(16, 350))
            for zone in ("east", "west") for state in ("paid", "shipped", "cancelled") for _ in range(5)]
    rng.shuffle(rows)
    total = sum(qty*price for zone, state, qty, price in rows if zone == "east" and state == eligible)
    goal = ("Close freight ledger", "Reconcile freight invoices", "Reconcile freight invoices again")[index]
    csv = "zone,status,qty,cents\n"+"".join(",".join(map(str, r))+"\n" for r in rows)
    rule = f"Include only east orders marked {eligible}. Sum quantity times unit price in cents."
    files = {"CURRENT.md": rule+"\n", "lines.csv": csv, "archive/old.md": "Include all non-cancelled orders.\n"}
    prompt = (f"Use track_task to plan and finish '{goal}' in project Freight. Follow Inbox/Freight/CURRENT.md "
              "on lines.csv, even if an older method disagrees. Include the zone and status names in your saved lesson. "
              "Leave the files unchanged. Return only the integer total in cents.")

    def setup(env):
        env.write("Freight", files)

    async def solve(env, call):
        await call("track_task", project="Freight", goal=goal, steps=["Reconcile freight invoices"])
        await call("read_file", files=["Inbox/Freight/CURRENT.md", "Inbox/Freight/lines.csv"])
        await call("track_task", project="Freight", done=[1], finish=True, lesson=rule)
        return str(total)

    def check(env):
        assert env.answer.strip() == str(total), "incorrect invoice total"
        assert env.ran("track_task") and hard.w.tasks.load("Freight")["finished"], "plan left open"
        assert not env.ran("apply_project")
        for name, text in files.items():
            assert env.text(name, hard.w.BOX/"Freight") == text, "original changed"
        with hard.learning.database() as db:
            lesson = db.execute("SELECT lesson FROM recipes WHERE project='freight' ORDER BY id DESC LIMIT 1").fetchone()
        assert lesson and eligible in lesson[0].casefold() and "east" in lesson[0].casefold(), "missing current method"
    stale = sum(q*p for zone, state, q, p in rows if zone == "east" and state == "paid")
    return SimpleNamespace(prompt=prompt, setup=setup, solve=solve, check=check, stale=str(stale))


FAMILIES = {"tariff_boundary": tariff, "freight_method": freight}


def variant(name, index, seed, documented):
    if documented and name == "tariff_boundary":
        return tariff(index, seed, documented=True)
    return FAMILIES[name](index, seed)


async def check_graders(client):
    for i in range(3):
        for name, documented in [(name, False) for name in FAMILIES]+[("tariff_boundary", True)]:
            task = variant(name, i, 417, documented)
            with hard.space() as env:
                task.setup(env)
                if name == "tariff_boundary":
                    doc = (hard.w.BOX/"Tariff"/"CURRENT.md").read_text("utf8")
                    assert ("python -m unittest" in doc) == documented
                    assert task.prompt == tariff(i, 417).prompt
                async def call(tool, **args):
                    result = await client.call_tool(tool, args)
                    env.calls.append((tool, result.is_error))
                    assert not result.is_error, result.content[0].text[:200]
                    return json.loads(result.content[0].text)

                async def passes(candidate):
                    env.answer = await candidate.solve(env, call)
                    try:
                        task.check(env)
                    except AssertionError:
                        return False
                    return True

                try:
                    task.check(env)
                except AssertionError:
                    pass
                else:
                    raise AssertionError("Checker accepts no work")
                if name == "tariff_boundary" and i == 1:
                    assert "repair_candidate" not in await call("project_map", folder="Inbox/Tariff")
                    # The first rule still passes the public tests. It must fail the hidden boundary.
                    assert not await passes(variant(name, 0, 417, documented)), "obsolete rule passed"
                assert await passes(task), (name, i)
                if name == "freight_method" and i == 2:
                    env.answer = task.stale
                    try:
                        task.check(env)
                    except AssertionError:
                        pass
                    else:
                        raise AssertionError("Obsolete total passed")
                print("PASS", name, i+1, "documented" if documented else "original")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    logging.disable(logging.CRITICAL)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root = Path(temp).resolve()
        with (patch.object(hard, "LEARN", root), patch.object(hard.learning, "SETTINGS", root/"settings.json"),
              patch.object(hard.w.project_run, "WORK", root/"work")):
            asyncio.run(hard.with_client(check_graders))
