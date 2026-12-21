"""Test request-local guidance on the unchanged Glimmer Workshop catalog."""
import json
from contextlib import contextmanager
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import api, run, trial, prior

READ = ("Before editing an existing project, use project_map to find the files. Map previews are "
        "incomplete. Call read_file separately on each file you plan to change, even when the map "
        "shows the target text. Read through next as needed. Use the returned source to choose "
        "exact, unique replacements. For example, to change two files, map the folder, read file A, "
        "read file B, then call revise_project once with both edits. Check the staged files against "
        "the request. An unchanged copy needs no edits.")
FORMAT = ('For a request like "only the number" or "just the code", skip optional commentary. '
          'Go straight to the tool recipient when evidence is needed. Send one user message with '
          'the requested result. For example, if the user asks for just the number of items and '
          'a tool confirms eight, the entire visible reply is 8. Preserve approvals, warnings and '
          'honest explanations of missing evidence or failed calls.')
OLD = "For a small project use project_map, then read relevant source before editing."


def instructions(text, edit=False, concise=False):
    # Reconstruct the pre-change control from the shipped text for repeat runs.
    if text.count(OLD) + text.count(READ) != 1:
        raise ValueError("Review the changed editing guidance")
    text = text.replace(OLD, READ) if edit else text.replace(READ, OLD)
    if concise:
        text += "\n\n"+FORMAT
    return text


def historical(experiment, edited_card=False):
    """Reproduce the pre-map trials without touching the installed bridge or favorite."""
    register = api.registration

    @contextmanager
    def original(client, root):
        import catalog
        w = catalog.workshop
        call = w.server.call_tool

        async def old_map(name, args, context):
            result = await call(name, args, context)
            if name == "project_map" and not result.is_error:
                data = json.loads(result.content[0].text)
                data.pop("before_edit", None)
                result.content[0].text = w.js(data)
            return result

        with patch.object(catalog, "PROMPT", instructions(catalog.PROMPT, edit=edited_card)), \
             patch.object(w.server, "call_tool", old_map), register(client, root) as pair:
            yield pair

    with patch.object(api, "registration", original):
        run(experiment)


def experiment(client, sid, card, out):
    for i, tag in enumerate(("read","recall","slots","deny","plain","lid")):
        for concise in ((True,False) if i%2 else (False,True)):
            mode = "recipient" if concise else "baseline"
            cfg = dict(card, description=instructions(card["description"], concise=concise))
            history = prior(tag, True) if tag in ("lid","read") else []
            row = trial(client, sid, cfg, mode, tag, history)
            row.update(phase="format", reminder=concise)
            print(json.dumps(row), file=out, flush=True)


if __name__ == "__main__":
    historical(experiment)
