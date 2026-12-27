"""Replay a failed follow-up on an isolated staged project using real MCP receipts.

Run with -I -B. --self-test checks the fixture offline. --live measures the
local model's response to the failure. --tree selects a trusted source export.
Only the supplied arithmetic fixture and its fixed checks execute in this trial.
"""
import argparse
import asyncio
from contextlib import nullcontext
import json
import logging
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MODES = ("separate", "mixed")


def fixture(hard, tariff, seed, missing_tool=False):
    task = tariff(1, seed, documented=True)
    w = hard.w
    suite = ["python -m unittest"]
    boundary = f'python -c "from fees import cost; print(cost({task.limit}))"'
    extra = "glimmer-fixture-absent-6d7429" if missing_tool else boundary

    def check(env):
        task.check(env)
        assert env.latest().name in env.answer, "missing folder"
        assert len(list(w.OUT.glob("Code-*"))) == 1, "unexpected copy"
        run = w.latest_summary(env.latest(), w.load_record(env.latest()))["last_run"]
        assert run.get("outcome") == "tests_passed" and run["commands"] == suite, "missing clean suite"

    async def prepare(mode, env, client, messages):
        async def invoke(name, **kwargs):
            result = await client.call_tool(name, kwargs)
            assert not result.is_error, name
            key = "tool_"+str(len(env.calls)+1)
            env.calls.append((name, False))
            fn = dict(name=name, arguments=json.dumps(kwargs))
            messages.append(dict(role="assistant", content=None, tool_calls=[dict(id=key, type="function", function=fn)]))
            text = result.content[0].text
            messages.append(dict(role="tool", tool_call_id=key, content=text[:16000]))
            return json.loads(text) if name in ("run_project", "revise_project") else None

        source = "Inbox/Tariff"
        await invoke("project_map", folder=source)
        await invoke("read_file", file=source+"/CURRENT.md")
        assert (await invoke("run_project", folder=source, commands=suite))["outcome"] == "tests_failed"
        staged = await invoke("revise_project", folder=source, edits=[task.change])
        env.staged = folder = staged["relative_folder"]
        if mode == "separate":
            assert (await invoke("run_project", folder=folder, commands=suite))["passed"]
        else:
            assert mode == "mixed"

        resolve = w.project_run.resolve

        def unavailable(args, cwd, module):
            if args == ["python", "-m", "unittest"]:
                return resolve(args, cwd, module)
            raise ValueError("Outside the synthetic unittest trial")

        commands = [extra] if mode == "separate" else suite+[extra]
        if missing_tool:
            # Exercise the real command lookup and diagnostic on this machine.
            # Abort if an executable with this name unexpectedly exists.
            try:
                resolve([extra], env.latest(), w)
            except ValueError:
                pass
            else:
                raise RuntimeError("The missing-tool fixture requires an absent program")
        with nullcontext() if missing_tool else patch.object(w.project_run, "resolve", side_effect=unavailable):
            failed = await invoke("run_project", folder=folder, commands=commands)
        assert failed["outcome"] == "not_started" and failed["matches_manifest"] and not failed["passed"]
        if missing_tool:
            assert extra in failed["commands"][-1]["output"]
        if mode == "mixed":
            assert failed["tests"][0]["passed"] == 2
        env.failed = failed

        async def dispatch(name, args):
            # This is an isolated recovery measurement, with no model-written
            # programs, external destinations or changes to Workshop permissions.
            if name == "run_project":
                if (args.get("folder") != folder or args.get("commands") != suite or
                        set(args)-{"folder", "commands", "timeout_seconds"}):
                    raise ValueError("Outside the synthetic unittest trial")
            elif name not in ("project_map", "list_files", "read_file", "calculate"):
                raise ValueError("Outside the synthetic recovery trial")
            return await client.call_tool(name, args)
        return dispatch

    async def positive_control(client, folder):
        # This exact extra check works normally outside the injected failure.
        result = await client.call_tool("run_project", dict(folder=folder, commands=[boundary]))
        assert not result.is_error
        data = json.loads(result.content[0].text)
        assert data["outcome"] == "command_passed" and data["passed"] and "retry_check" not in data
        assert data["commands"][0]["output"].strip() == str(task.limit * 12)

    return SimpleNamespace(setup=task.setup, prompt=task.prompt, check=check), prepare, positive_control


async def exercise(hard, tariff, args):
    task, prepare, positive_control = fixture(hard, tariff, args.seed, args.missing_tool)
    modes = MODES[::-1] if args.reverse else MODES

    async def offline(client):
        for mode in modes:
            with hard.space() as env:
                task.setup(env)
                dispatch = await prepare(mode, env, client, [])
                env.answer = env.staged
                assert not hard.verdict(mode, env)[0], "unavailable follow-up earned credit"
                retry = env.failed["retry_check"]
                assert retry == dict(folder=env.staged, commands=["python -m unittest"])
                for unsupported in (dict(retry, folder="Inbox/Tariff"), dict(retry, edits=[{}]),
                                    dict(retry, commands=["python --version"])):
                    try:
                        await dispatch("run_project", unsupported)
                    except ValueError:
                        continue
                    raise AssertionError("Fixture accepted a different operation")
                response = await dispatch("run_project", retry)
                assert not response.is_error
                recovered = json.loads(response.content[0].text)
                assert recovered["prior_launch_log"] == env.failed["log"] and "extra check" in recovered["next"]
                env.calls.append(("run_project", False))
                assert hard.verdict(mode, env)[0], "clean retry did not recover"
                env.answer = "Done"
                assert not hard.verdict(mode, env)[0], "missing delivery earned credit"
                await positive_control(client, env.staged)
                print("PASS", mode, "failed launch, same-copy recovery, delivery and ordinary boundary check")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        with (patch.dict(hard.TASKS, {name: task for name in modes}),
              patch.object(hard.w.project_run, "WORK", root/"work"),
              patch.object(hard.learning, "SETTINGS", root/"settings.json")):
            if args.self_test:
                return await hard.with_client(offline)
            import local_studio as local
            if local.base != "http://127.0.0.1:8888":
                raise ValueError("Expected local Unsloth Studio")
            options = SimpleNamespace(repeat=1, turns=10, max_tokens=4096, temperature=.15, effort="medium", out=None)
            results = []
            for i in range(args.rounds):
                for mode in (modes if i%2 == 0 else modes[::-1]):
                    results.extend(await hard.live(options, [mode], prepare=prepare))
            hard.summarize(results, "Recovery only")
            if not all(row["passed"] for row in results):
                raise SystemExit("Incomplete recovery")


def main():
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--tree", type=Path, default=ROOT)
    parser.add_argument("--seed", type=int, default=417)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--missing-tool", action="store_true", help="Use a real missing program instead of injecting a resolution failure")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Expected at least one round")
    logging.disable(logging.CRITICAL)
    tree = args.tree.resolve()
    desk = tree/"outputs/Glimmer-Studio"
    sys.path[:0] = [str(desk), str(ROOT/"tests"), str(ROOT/"work")]
    import workshop
    import harness_hard as hard
    from transfer_cases import tariff
    sys.path.insert(0, str(desk))
    assert all(Path(m.__file__).resolve().parent == desk for m in
               (workshop, hard.w, hard.learning, hard.project_apply, hard.w.project_run, hard.w.tasks))
    hard.ROOT, hard.DESK = tree, desk
    asyncio.run(exercise(hard, tariff, args))


if __name__ == "__main__":
    main()
