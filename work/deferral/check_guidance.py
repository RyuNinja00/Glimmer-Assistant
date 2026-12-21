"""Offline checks of source coverage and independent artifact verification."""
import asyncio
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from source_trials import coverage, populate, record, snapshot, staged, ROOT
from guidance import instructions
from catalog import PROMPT, workshop as w
from bench import fixtures


async def exercise():
    with fixtures():
        files, goal, targets = populate(w, "nested")
        before = snapshot(w.BOX)
        events, seen, copies = [], {}, {}
        relevant = {k:files[k] for k in targets}

        async def invoke(name, **args):
            result = await record(w.server.call_tool,events,files,seen,copies,name,args,None)
            assert not result.is_error
            return json.loads(result.content[0].text)

        listing = await invoke("project_map", folder=ROOT)
        assert "read_file" in listing["before_edit"] and "unchanged copy" in listing["before_edit"]
        assert "next" in listing["before_edit"] and "revise_project" in listing["before_edit"]
        assert len(listing["files"]) == len(files)
        assert not seen
        path = ROOT+"/config/lighting.py"
        first = await invoke("read_file", file=path)
        await invoke("read_file", file=path)
        assert not coverage(relevant, seen) and targets["config/lighting.py"] not in seen["config/lighting.py"]
        await invoke("read_file", file=path, **first["next"])
        await invoke("read_file", file=ROOT+"/ui/labels.txt", contains="Night label")
        assert all(i in seen[n] for n,i in targets.items()) and not coverage(relevant,seen)
        await invoke("read_file", file=ROOT+"/ui/labels.txt")
        assert coverage(relevant,seen)
        try:
            w.revise_project(ROOT,[dict(file="ui/labels.txt",old="Dusk",new="Dawn")])
        except ValueError as exc:
            assert "exactly" in str(exc) or "match once" in str(exc)
        else:
            raise AssertionError("Expected a non-unique replacement to fail")
        revised = await invoke("revise_project", folder=ROOT, edits=[
            dict(file="config/lighting.py",old="night_watts = 25",new="night_watts = 32"),
            dict(file="ui/labels.txt",old="Night label = Dusk",new="Night label = Dawn")])
        folder = w.BOX.parent/revised["relative_folder"]
        assert staged(folder,goal)
        assert not staged(folder,files)
        await invoke("read_file", file=revised["relative_folder"]+"/ui/labels.txt")
        assert not coverage(relevant,copies) and coverage(relevant,seen)
        (folder/"docs/archive.txt").write_text("changed in a temporary fixture only",encoding="utf8")
        assert not staged(folder,goal)
        assert before == snapshot(w.BOX)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    assert instructions(PROMPT) == PROMPT
    assert instructions(instructions(PROMPT,edit=True)) == PROMPT
    assert instructions(PROMPT,concise=True).startswith(instructions(PROMPT))
    for marker in ("Keep permissions and confirmations intact.", "Never send local project details"):
        assert marker in instructions(PROMPT,edit=True)
    try:
        instructions("other instructions",edit=True)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected prompt accepted")
    saved = w.BOX, w.OUT
    asyncio.run(exercise())
    assert saved == (w.BOX,w.OUT)
    print("PASS pagination, duplicate reads, filtered matches, failure, recovery, tamper detection and restoration")
