"""Revised experimental descriptions. Keep the release catalog and original trial reproducible."""
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import SHORT, SERVER, catalog, native, name
from check import PROBES

REVISED = {
    **SHORT,
    "read_file": "Extract rows from Excel workbooks, text lines, PDF pages or Word paragraphs. No OCR.",
    "inspect_cad": "Measure Inbox STL or STEP files, fit, extents and original DryBox lid height (tray_lid).",
    "test_page": next(i["description"] for i in catalog(False)[0] if i["name"]=="test_page"),
    "calculate": "Evaluate arithmetic, multiplication (times), powers and trig in radians. No code.",
    "build_cad": "Create STEP and STL in mm. Plate needs width, depth, height, radius and holes [[x,y,diameter]]. Tray accepts overrides. Part needs ops [[add/cut,box/cylX/cylY/cylZ,x,y,z,sizeX,sizeY,sizeZ]], cylinder diameter,length,0. One solid per operation. Check reports before claiming success.",
    "revise_project": "Stage a project copy. Supply edits [{file,old,new}] with unique matches and relative paths or [] for no changes.",
    "shop_compare": "Compare public store prices or Amazon offers. Supply saved_files alone for Inbox offer JSON. Search leads cannot verify prices.",
    "deep_research": "Research public sources or check facts. For URLs give questions, omit topic. Cite returned evidence only. Never send private data.",
}


def candidate():
    payload = [dict(tool, description=REVISED[tool["name"]]) for tool in catalog(False)[0]]
    with patch.object(native, "_mcp_listed_resources", return_value=[]):
        return payload, native._mcp_specs_for_server(SERVER, payload)


FRESH = {
    "list_files": ["Which folders did we generate recently?"],
    "read_file": ["Pull the first paragraph from my Word document."],
    "summarize_csv": ["Find missing readings in the CSV export."],
    "calculate": ["Compute 32 divided by 8."],
    "check_fit": ["Will the part fit if I need clearance on both sides?"],
    "inspect_cad": ["Get the Z extent of a STEP model."],
    "tray_report": ["How many vents in the factory DryBox design?"],
    "build_cad": ["Make a plate with two mounting holes."],
    "stage_code": ["Prepare a fresh Javascript file for a counter."],
    "patch_copy": ["Change a unique sentence in a duplicate of the readme."],
    "save_handoff": ["Write down today's decisions so we can pick this up tomorrow."],
    "find_handoffs": ["What did we put in the last few handoffs?"],
    "github_snapshot": ["List issues for github.com/owner/repo."],
    "project_map": ["Locate the entry point inside my source tree."],
    "revise_project": ["Duplicate the project and change both CSS files."],
    "test_page": ["Verify the staged HTML layout at phone widths."],
    "resume_project": ["Reopen the last working build of my timer."],
    "project_memory": ["Remove the outdated nozzle preference for the printer."],
    "deep_research": ["Cross-check this claim against independent sources."],
    "shop_compare": ["Where can I buy a replacement motor for less?"],
    "browser_read": ["Expand the nested replies in my saved thread."],
}


def compare(probes=PROBES):
    rows = []
    variants = {"full":catalog(False), "short":catalog(True), "revised":candidate()}
    for expected, queries in probes.items():
        for query in queries:
            row = dict(expected=expected, query=query)
            for mode, (_, specs) in variants.items():
                indexes = native._mcp_ranked(specs, query)[0][:5]
                hits = [name(specs[i]) for i in indexes]
                row[mode] = hits.index(expected)+1 if expected in hits else None
            rows.append(row)
    return rows


if __name__ == "__main__":
    probes = compare()
    for mode in ("full", "short", "revised"):
        print(mode, sum(r[mode] == 1 for r in probes), "first,", sum(bool(r[mode]) for r in probes), "top five")
    for row in probes:
        if row["full"] == 1 and row["revised"] != 1:
            print("First-place regression", row)
    for row in compare(FRESH):
        if row["revised"] != 1:
            print("Fresh probe", row)
