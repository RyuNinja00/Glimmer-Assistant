"""Retest a fresh registration and a different seed, with the published tool definitions."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import api, prior, trial
from source_trials import permitted, turn
from guidance import historical, instructions

# This phrase is only part of synthetic test questions. It never rewrites live messages.
REQUEST = (" No preamble or progress messages. Call the tool first, then give the final answer. "
           "Keep any necessary permission requests or error reports.")


def experiment(client, sid, card, out):
    from catalog import PROMPT
    from bench import CASES, fixtures
    assert card["description"] == instructions(PROMPT, edit=True)
    exported = client.call("/api/characters/"+card["id"]+"/export?format=json")
    assert exported["data"]["description"] == PROMPT
    print("PASS saved favorite and exported instructions", flush=True)
    with patch.object(api, "allowed", permitted):
        for tag in ("nested", "small"):
            with fixtures():
                row = turn(client,sid,card,tag,True,237)
                print(json.dumps(dict(row, phase="registered_edit")), file=out, flush=True)
    for i, tag in enumerate(("lid", "read", "slots", "deny", "plain")):
        original = CASES.get(tag)
        for extra in ((False,) if not original or tag=="plain" else (bool(i%2), not bool(i%2))):
            mode = "question" if extra else "saved"
            question = {tag:(original[0]+REQUEST,*original[1:])} if extra else {}
            with patch.dict(CASES, question):
                history = prior(tag,True) if tag in ("lid","read") else []
                row = trial(client,sid,card,mode,tag,history)
            print(json.dumps(dict(row,phase="registered_format")),file=out,flush=True)


if __name__ == "__main__":
    historical(experiment, edited_card=True)
