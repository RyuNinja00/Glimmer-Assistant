"""Synthetic multi-file application and independent copy checks for Workshop."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

RATE = "src/billing/core/rate.js"
LABEL = "src/view/label.js"
STEPS = [["expect", "title", "Freight"], ["click", "add"], ["expect", "amount", "57"]]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
EDITS = [dict(file=RATE, old="17", new="19"), dict(file=LABEL, old="Parcel", new="Freight")]


def populate(folder, count=120, images=32, chars=1_190_000):
    source = {
        "index.html": """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Estimator</title><link rel="stylesheet" href="style.css"></head>
<body><h1 id="title"></h1><button id="add">Quote three units</button>
<output id="amount"></output><script src="src/billing/core/rate.js"></script>
<script src="src/view/label.js"></script><script src="app.js"></script></body></html>""",
        "app.js": """document.getElementById('title').textContent = label;
document.getElementById('add').onclick = () => {
  document.getElementById('amount').textContent = String(rate * 3);
};""",
        "style.css": "body { max-width: 44rem; margin: 1rem auto; }\n",
        RATE: "// Domestic quote\n" + "// reserved\n"*180 + "const rate = 17;\n",
        LABEL: "const label = 'Parcel';\n",
        "src/archive/rate.js": "const rate = 17;\n",
        "src/archive/label.js": "const label = 'Parcel';\n",
    }
    rows = count - len(source)
    size, extra = divmod(chars - sum(map(len, source.values())), rows)
    for i in range(rows):
        line = f"zone {i:03d} | Parcel | base 17 | archived | reference only\n"
        length = size + (i < extra)
        source[f"data/region{i%8}/table{i:03d}.txt"] = (line*(length//len(line)+1))[:length]
    assert sum(map(len, source.values())) == chars and len(source) == count
    original = {name: body.encode() for name, body in source.items()}
    original.update({f"images/zone{i:02d}.png": PNG for i in range(images)})
    for name, data in original.items():
        p = folder/name
        p.parent.mkdir(exist_ok=True, parents=True)
        with p.open("xb") as f:
            f.write(data)
    expected = original.copy()
    for edit in EDITS:
        name = edit["file"]
        expected[name] = original[name].replace(edit["old"].encode(), edit["new"].encode())
    return original, expected


def question(folder):
    return (f"Use project_map on {folder}. Update the active estimator in a new Results copy. "
            f"In {RATE} change the rate from 17 to 19 and in {LABEL} change Parcel to Freight. "
            "Leave the archive, tables and images alone. Read both complete sources before one "
            "revise_project call. Then use read_file on both changed Results files to check your work. "
            "Report the Results path and both values. No other actions.")


def packing(folder):
    """A second project with discoverable paths, archived duplicates and runnable checks."""
    active = {
        "warehouse/rules/minimum.py": b"def pack(quantity):\n    return max(quantity, 4)  # CRATE_MINIMUM\n",
        "warehouse/spec/limits.json": b'{"CRATE_MINIMUM": 4, "MAX_LOAD": 40}\n',
        "manual/shipping.md": b"# Packing\nCRATE_MINIMUM is 4 units per crate.\n",
    }
    original = dict(active)
    original.update({"archive/"+name: data for name, data in active.items()})
    original["verify.py"] = b"""from pathlib import Path
import json
import runpy
root = Path(__file__).parent
pack = runpy.run_path(str(root/'warehouse/rules/minimum.py'))['pack']
limits = json.loads((root/'warehouse/spec/limits.json').read_bytes())
assert limits == dict(CRATE_MINIMUM=6, MAX_LOAD=40)
assert [pack(i) for i in (0, 4, 6, 9)] == [6, 6, 6, 9]
assert 'CRATE_MINIMUM is 6 units' in (root/'manual/shipping.md').read_text()
"""
    for i in range(77):
        original[f"logs/batch{i:03d}.csv"] = ("id,weight,crates\n"+"".join(
            f"{i}-{j},40,4\n" for j in range(600))).encode()
    for name, data in original.items():
        p = folder/name
        p.parent.mkdir(exist_ok=True, parents=True)
        with p.open("xb") as f:
            f.write(data)
    expected = original.copy()
    expected.update({name: data.replace(b"4", b"6", 1) for name, data in active.items()})
    return original, expected


def packing_question(folder):
    return (f"In {folder}, raise CRATE_MINIMUM from 4 to 6 across the active Python rule, "
            "JSON specification and shipping manual. Use project_map with the search term "
            "CRATE_MINIMUM to find them. Keep the archive, logs, test and maximum load unchanged. "
            "Stage one revised copy with revise_project. Report the folder and files changed. "
            "Only use project_map, read_file and revise_project. I'll run the tests separately.")


def verify_packing(folder):
    # Execute only the known synthetic files in an isolated, freshly reconstructed directory.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        original, expected = packing(root)
        verify(folder, expected)
        for name in original:
            if original[name] != expected[name]:
                (root/name).write_bytes(expected[name])
        subprocess.run([sys.executable, "-I", "-B", str(root/"verify.py")],
                       cwd=root, check=True, timeout=15)


def verify(folder, expected):
    manifest = json.loads((folder/"verification.json").read_bytes())
    prefix = "Results/"+folder.name+"/"
    assert set(manifest) == {prefix+n for n in expected}
    for name, data in expected.items():
        assert (folder/name).read_bytes() == data, name
        assert manifest[prefix+name]["sha256"] == hashlib.sha256(data).hexdigest(), name


def verify_source(folder, original):
    assert {p.relative_to(folder).as_posix():p.read_bytes()
            for p in folder.rglob("*") if p.is_file()} == original


def reject(reason, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        assert reason in str(exc), str(exc)
    else:
        raise AssertionError("Unexpected success for "+reason)


def exercise(w, browser):
    src = w.BOX/"Estimator"
    folder = "Inbox/Estimator"
    original, expected = populate(src)
    mapped = w.project_map(folder)
    assert len(mapped) > 16000 and '"before_edit"' in mapped[:1000]
    data = json.loads(mapped)
    assert len(data["files"]) == data["file_count"] == 120
    assert len(data["images"]) == data["image_count"] == 32
    assert data["omitted_count"] == 0 and 'const rate = 17' not in mapped[:16000]
    hits = json.loads(w.project_map(folder, "const rate = 17"))["files"]
    assert {row["file"] for row in hits[:2]} == {RATE, "src/archive/rate.js"}
    assert {row["file"] for row in hits} == {row["file"] for row in data["files"]}
    page = json.loads(w.read_file(folder+"/"+RATE))
    assert page["next"] and len(page["lines"]) == 180
    tail = json.loads(w.read_file(folder+"/"+RATE, **page["next"]))
    assert tail["next"] is None and "182: const rate = 17;" in tail["lines"]
    # RC3 raised the project limits. Extra text still stops with advice. Extra images and
    # very deep files are left out by name.
    with patch.object(w, "MAX_TEXT_FILES", 120):
        (src/"one.txt").write_bytes(b"x")
        reject("120 text", w.revise_project, folder, [])
        (src/"one.txt").unlink()
    with patch.object(w, "MAX_IMAGES", 32), patch.object(w, "MAX_DEPTH", 4):
        for name, reason in (("zz.png", "image limit"), ("src/billing/core/deep/file.txt", "too deep")):
            path = src/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x")
            found = json.loads(w.project_map(folder))
            assert found["omitted_count"] == 1 and name in found["omitted"][0] and reason in found["omitted"][0]
            path.unlink()
    assert (w.MAX_TEXT_FILES, w.MAX_IMAGES, w.MAX_DEPTH, w.MAX_TEXT_CHARS) == (1500, 120, 12, 20_000_000)
    pad = src/"data/region0/table000.txt"
    content = pad.read_bytes()
    pad.write_bytes(content + b"x"*10000)
    with patch.object(w, "MAX_TEXT_CHARS", 1_200_000-1):
        reject("1,199,999 characters", w.project_map, folder)
    assert json.loads(w.project_map(folder))["file_count"] == 120
    pad.write_bytes(content)
    reject("match once", w.revise_project, folder, [dict(file=RATE, old="reserved", new="new")])
    assert not list(w.OUT.iterdir())
    print("PASS full map, search priority, pagination, counts, depth, text ceiling and ambiguous edit")
    revised = w.revise_project(folder, EDITS)
    assert len(revised) > 16000 and '"changed"' in revised[:2000]
    result = json.loads(revised)
    assert set(result["changed"]) == {RATE, LABEL}
    assert result["file_count"] == 120 and result["image_count"] == 32
    dst = Path(result["folder"])
    verify(dst, expected)
    verify_source(src, original)
    assert json.loads(w.revise_project(folder, []))["changed"] == []
    copy = json.loads(w.resume_project("Estimator"))["latest"]
    verify(w.OUT.parent/copy["folder"], original)
    entry = result["relative_folder"]+"/index.html"
    for name, reason in ((RATE, "Hash mismatch"), ("images/zone00.png", "Image hash mismatch")):
        (dst/name).write_bytes(expected[name]+b" ")
        reject(reason, w.test_page, entry)
        (dst/name).write_bytes(expected[name])
    verify(dst, expected)
    print("PASS two-file revision, unchanged copy, all 152 hashes, tamper detection and restoration")
    if browser:
        report = json.loads(w.test_page(entry, True, STEPS))
        assert report["passed"] and [s["width"] for s in report["screens"]] == [360, 390, 1280], report["screens"]
        print("PASS interactive quote at 360, 390 and 1280 px")
    source, target = packing(w.BOX/"Packing")
    listing = json.loads(w.project_map("Inbox/Packing", "CRATE_MINIMUM"))
    changes = [dict(file=n, old=source[n].decode(), new=target[n].decode())
               for n in source if source[n] != target[n]]
    assert all(row["matches"] for row in listing["files"][:7])
    copy = json.loads(w.revise_project("Inbox/Packing", changes))
    verify_packing(Path(copy["folder"]))
    verify_source(w.BOX/"Packing", source)
    print("PASS 84-file packing project, three edits, archived controls and isolated Python checks")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"outputs/Glimmer-Studio"))
    import workshop
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with patch.object(workshop, "BOX", root/"Inbox"), patch.object(workshop, "OUT", root/"Results"):
            workshop.OUT.mkdir()
            exercise(workshop, "--browser" in sys.argv)
