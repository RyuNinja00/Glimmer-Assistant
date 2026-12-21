"""Confirm scoped edit advice with the original saved instructions, actual MCP and full tool list."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import api, prior, run, trial
from source_trials import permitted, turn
from guidance import instructions


def experiment(client, sid, card, out):
    from bench import fixtures
    from catalog import PROMPT, workshop as w
    assert instructions(PROMPT) == card["description"] == PROMPT
    assert client.call("/api/characters/"+card["id"]+"/export?format=json")["data"]["description"] == PROMPT
    call = w.server.call_tool

    async def baseline(name,args,context):
        result = await call(name,args,context)
        if name == "project_map" and not result.is_error:
            data = json.loads(result.content[0].text)
            assert data.pop("before_edit")
            result.content[0].text = w.js(data)
        return result

    with patch.object(api,"allowed",permitted):
        for tag, seed, enabled in (
            ("small",113,False), ("small",113,True), ("nested",42,True),
            ("copy",42,True), ("missing",42,True), ("small",237,True), ("small",237,False)
        ):
            with fixtures(), patch.object(w.server,"call_tool",call if enabled else baseline):
                row = turn(client,sid,card,tag,False,seed)
                row.update(mode="scoped" if enabled else "control")
                print(json.dumps(row),file=out,flush=True)
    for tag in ("lid","read","deny"):
        history = [] if tag == "deny" else prior(tag,True)
        row = trial(client,sid,card,"scoped",tag,history)
        print(json.dumps(row),file=out,flush=True)


if __name__ == "__main__":
    run(experiment)
