"""Verify edit steps in a fresh fixture, including directory and staged copy reads."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import api, run, prior, trial
from workflows import FILES, descriptions, fixture_data, inventory, test


def allow_edit(name, args):
    # Workshop's path validation confines all these calls to the temporary Inbox and Results.
    if name in ("list_files", "read_file", "project_map"):
        return True
    return (name == "revise_project" and args.get("folder") == "Inbox/Beacon"
            and args.get("project","") in ("","Beacon"))


def experiment(client, sid, card, out):
    from catalog import workshop as w
    from bench import fixtures
    with descriptions("selective"):
        api.refresh(client, sid)
        for tag in ("lid","read"):
            row = trial(client, sid, card, "selective", tag, prior(tag))
            print(json.dumps(dict(row, phase="selective")), file=out, flush=True)
    original = w.server.call_tool
    completed = []

    async def observe(name, args, context):
        result = await original(name, args, context)
        if not result.is_error:
            if name == "read_file":
                path = json.loads(result.content[0].text)["file"].replace("\\","/")
                area = "copy" if path.startswith("Results/") else "source"
                leaf = path.rsplit("/",1)[-1]
                completed.append(area+"/"+(leaf if leaf in FILES else "other"))
            else:
                completed.append(name)
        return result

    with inventory(client) as (other, visits), patch.object(api, "allowed", allow_edit), \
         patch.object(w.server, "call_tool", observe):
        for mode in ("selective","short","full"):
            with fixtures(), descriptions(mode):
                api.refresh(client, sid)
                fixture_data(w)
                def originals():
                    return {p.relative_to(w.BOX):p.read_bytes() for p in w.BOX.rglob("*") if p.is_file()}
                before = originals()
                completed.clear()
                row = test(client, [sid,other], card, mode, "edit", visits, 113)
                assert before == originals()
                i = completed.index("revise_project") if "revise_project" in completed else 0
                reads = {"source/"+name for name in FILES}
                row.update(phase="edit_retry", completed=list(completed), originals_unchanged=True,
                           sources_before_edit=reads <= set(completed[:i]) and "project_map" in completed[:i],
                           copies_after_edit={"copy/"+name for name in FILES} <= set(completed[i+1:]))
                print(json.dumps(row), file=out, flush=True)


if __name__ == "__main__":
    run(experiment)
