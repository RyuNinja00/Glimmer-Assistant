"""Local, read-only Glimmer Lab connector. No filesystem path is supplied by the model."""
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Literal
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PY = ROOT.parent / "work/cad-env/Scripts/python.exe"
FILES = json.loads((HERE / "verified-files.json").read_bytes())
PARTS = {"bracket": "Bracket/part.stl", "plate": "Plate/plate.stl",
         "tray_body": "DryBox-Tray/body.stl", "tray_lid": "DryBox-Tray/lid.stl"}
server = MCPServer("glimmer-cad", log_level="ERROR")
readonly = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

def verified(relative):
    p = ROOT / relative
    if (p.resolve() != p or p.stat().st_size > 8_000_000
            or hashlib.sha256(p.read_bytes()).hexdigest() != FILES[relative]):
        raise ValueError("File changed since validation. Recheck it in Glimmer Lab.")
    return p

@server.tool(annotations=readonly, structured_output=False)
def inspect_mesh(part: Literal["bracket", "plate", "tray_body", "tray_lid"]) -> str:
    """Measure one saved Glimmer Lab STL now. Returns XYZ extents in mm, triangles, watertightness, bodies and volume in cubic mm. Only the four named examples are available."""
    target = verified(PARTS[part])
    inspector = verified("Glimmer-Lab/cad.py")
    measured = subprocess.run([str(PY), "-B", "-I", str(inspector), "inspect", str(target)],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=45, cwd=HERE)
    if measured.returncode:
        raise ValueError("Lab inspector failed. No measurement available.")
    result = json.loads(measured.stdout)
    return json.dumps(dict(part=part, units="mm, mm^3", source=PARTS[part], **result))

@server.tool(annotations=readonly, structured_output=False)
def read_tray_checks() -> str:
    """Look up the saved DryBox tray design report. Use for nominal clearance per side, slot count, assembled STEP dimensions, validity and overlap. These are saved checks, not a fresh inspection."""
    p = verified("DryBox-Tray/checks.json")
    for part in ("tray_body", "tray_lid"):
        verified(PARTS[part])
    verified("DryBox-Tray/assembled.step")
    data = json.loads(p.read_bytes())
    return json.dumps(dict(source="DryBox-Tray/checks.json", units=data["units"], assembled=data["assembled"]))

if __name__ == "__main__":
    server.run(transport="stdio")
