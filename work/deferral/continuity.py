"""Compare stable tool listings and a revised candidate during longer synthetic project chats."""
import argparse
from contextvars import Context
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench
from candidate import candidate, compare, FRESH
from catalog import SERVER, SEARCH, catalog, compact, native, name, PREFIX
from local import local_model
from disposable import BINARY

# Chosen from the project, file and memory workflows, not observed usage.
CORE = ("resume_project", "project_memory", "list_files", "read_file", "project_map")
CONTEXT = 49152


def connectors(revised=False, extra=False):
    payload, specs = candidate() if revised else catalog(False)
    servers = [(SERVER, payload, specs)]
    if extra:
        # A second, deliberately ambiguous copy. No registration or network.
        other = dict(id="abdcef0123456789", display_name="Fixture Workshop")
        with patch.object(native, "_mcp_listed_resources", return_value=[]):
            servers.append((other, payload, native._mcp_specs_for_server(other, payload)))
    return servers


def choose(servers, ctx, count, mode, question, tid):
    def select():
        share = .05 if mode in ("early", "fixed") else .10
        native.set_mcp_listing_context_tokens(ctx, thread_id=tid, messages=[dict(role="user",content=question)])
        with patch.object(native, "_MCP_TOOL_SEARCH_SHARE", share), \
             patch.object(native, "_loaded_token_counter", return_value=count):
            listed = native._mcp_listing(servers)
            if mode == "fixed" and listed and name(listed[0]) == SEARCH:
                schemas = {s["function"]["name"]:s for _, _, specs in servers for s in specs}
                return native._mcp_fill(listed[:1], [PREFIX+t for t in CORE], schemas, ctx)
            return listed
    return Context().run(select)


def sizes(count):
    rows = []
    for extra in (False, True):
        for mode in ("full", "early", "fixed", "revised"):
            servers = connectors(mode == "revised", extra)
            all_specs = [s for _, _, specs in servers for s in specs]
            for spec in all_specs:
                hit, exact = native._mcp_ranked(all_specs, spec["function"]["name"])
                assert exact == 1 and all_specs[hit[0]] == spec
            assert not native._mcp_ranked(all_specs, "zxxyyzz998877")[0]
            for ctx in (16384, 24576, CONTEXT):
                tid = f"fixture-{mode}-{ctx}-{extra}"
                first = choose(servers, ctx, count, mode, bench.CASES["recall"][0], tid)
                second = choose(servers, ctx, count, mode, bench.CASES["lid"][0], tid)
                assert first == second
                search = name(first[0]) == SEARCH
                assert search or first == all_specs
                rows.append(dict(mode=mode, catalog=len(all_specs), context=ctx, search=search,
                                 initial=len(first)-int(search), stable=first == second,
                                 serialized=count(compact(all_specs)), listed=count(compact(first))))
    return rows


class Conversation:
    def __init__(self, client):
        self.client = client
        self.count = client.count
        self.history = []
        for i in range(12):
            self.history.extend([
                dict(role="user", content=f"Summarize iteration {i+1} of the synthetic enclosure project. "
                     "We are comparing bracket locations and have not chosen a final mounting position. "
                     "Keep each design separate and leave the source files untouched."),
                dict(role="assistant", content=f"Iteration {i+1} is a draft. The left mounting point was "
                     f"moved by {i+2} mm. The right mounting point is unchanged. Check cable clearance, "
                     "wall thickness and alignment before deciding which version to keep.")])

    def chat(self, messages, tools, cache):
        return self.client.chat([messages[0], *self.history, *messages[1:]], tools, cache)


def experiment(client, output, short_only=False):
    if short_only:
        run_modes(client, output, ("short",))
        return
    report = dict(ranks=compare(), fresh=compare(FRESH), sizes=sizes(client.count))
    print(json.dumps(report), file=output, flush=True)
    run_modes(client, output, ("full", "early", "fixed", "revised"))


def run_modes(client, output, modes):
    for mode in modes:
        conversation = Conversation(client)
        servers = [(SERVER, *catalog(True))] if mode == "short" else connectors(mode == "revised")
        tid = "history-"+mode

        def listing(arm, query, ctx, count):
            return choose(servers, ctx, count, arm, query, tid)

        def lookup(arm, args):
            specs = servers[0][2]
            indexes, exact = native._mcp_ranked(specs, args.get("query", ""))
            limit = max(exact, native._mcp_search_limit(args.get("limit")))
            return [specs[i] for i in indexes[:limit]]

        with patch.object(bench, "listing", listing), patch.object(bench, "lookup", lookup):
            for i, tag in enumerate(("recall","read","csv","math","slots","lid","plain")):
                row = bench.trial(conversation, mode, tag, CONTEXT, i > 0)
                conversation.history.extend([
                    dict(role="user", content=bench.CASES[tag][0]),
                    dict(role="assistant", content=row.pop("answer", ""))])
                print(mode, tag, row["passed"], row["calls"], row["seconds"], flush=True)
                print(json.dumps(row), file=output, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--short-only", action="store_true", help="Repeat with the original short descriptions")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O")
    with args.output.open("x", encoding="utf8") as out, bench.fixtures(), \
         patch.object(native, "_MCP_HELD_THREADS", {}), patch.object(native, "_MCP_LOADED_THREADS", {}), \
         patch.object(native, "current_account_id", return_value="fixture"), \
         local_model(args.model, BINARY, CONTEXT, 53) as model:
        model.chat([dict(role="user", content="Say OK")], [], cache=False)
        experiment(model, out, args.short_only)
