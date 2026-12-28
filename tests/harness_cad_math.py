"""Offline scalar, coordinate, tolerance and drilling regressions via Workshop MCP."""
import asyncio
import json
import logging
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


def check_export(path):
    """Run under cad-env. Read real hole centers and diameters on both planar faces."""
    import cadquery as cq
    import trimesh

    solid = cq.importers.importStep(str(path)).val()
    mesh = trimesh.load_mesh(str(path.with_suffix(".stl")), process=True)
    assert solid.isValid() and len(solid.Solids()) == 1
    assert mesh.is_volume and mesh.body_count == 1 and abs(mesh.volume / solid.Volume() - 1) < .002
    faces = [[], []]
    for edge in solid.Edges():
        if edge.geomType() != "CIRCLE" or abs(edge.Length() - math.tau * edge.radius()) > .0001:
            continue
        x, y, z = edge.arcCenter().toTuple()
        assert abs(z) < 1e-6 or abs(z - 7) < 1e-6
        faces[int(z > 1)].append([x, y, 2 * edge.radius()])
    expected = [[29.675373, -2.233503, 4.48], [1.637670, -24.974619, 5.38],
                [-11.088710, 0, 6.68], [12.259907, 14.010152, 7.38]]
    for face in faces:
        assert len(face) == len(expected)
        for actual, wanted in zip(sorted(face), sorted(expected)):
            assert math.dist(actual, wanted) < .00001


if __name__ == "__main__" and sys.argv[1:2] == ["--probe"]:
    check_export(Path(sys.argv[2]))
    raise SystemExit

from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outputs/Glimmer-Studio"))
import cad_math
import workshop as w


async def exercise(client):
    await client.initialize()
    tools = {t.name: t for t in (await client.list_tools()).tools}
    assert len(tools) == 27 and "yaw_deg" in tools["check_fit"].input_schema["properties"]

    async def call(name, **args):
        result = await client.call_tool(name, args)
        assert not result.is_error, result.content[0].text
        return json.loads(result.content[0].text)

    async def reject(name, **args):
        result = await client.call_tool(name, args)
        assert result.is_error, (name, args)
        return result.content[0].text

    for u, v, xy in [(16, 13, [14, 0]), (-21, 9, [-11.4, 27.2]),
                     (-18, -11, [-25.6, 12.8]), (14, -14, [-8.8, -14.6])]:
        expr = f"((0.6*({u}) - (-0.8)*({v}) - 6), (-0.8*({u}) + 0.6*({v}) + 5))"
        out = await call("calculate", expression=expr)
        assert math.dist(out["result"], xy) < 1e-10 and out["expression"] == expr
    for expr, wanted in [
        ("(-19, -12)", [-19, -12]), ("(-16,13)", [-16, 13]),
        ("[sqrt(81),2**60,round(1.25,1)]", [9, 2**60, 1.2]),
        ("[(1,2),[3,-4]]", [[1, 2], [3, -4]]),
        ("((1,2),(3,4))", [[1, 2], [3, 4]]),
        ("[[1,2,4],[3,4,5]]", [[1, 2, 4], [3, 4, 5]]),
        ("atan2(0,1)+hypot(3,4)", 5), ("2**60+1", 2**60+1)
    ]:
        assert (await call("calculate", expression=expr))["result"] == wanted
    flat = ("(14/0.981 + 0.013*0/(0.981*0.994), 0/0.994, -11.4/0.981 + 0.013*27.2/(0.981*0.994), "
            "27.2/0.994, -25.6/0.981 + 0.013*12.8/(0.981*0.994), 12.8/0.994, "
            "-8.8/0.981 + 0.013*(-14.6)/(0.981*0.994), -14.6/0.994)")
    coords = (await call("calculate", expression=flat))["result"]
    assert len(coords) == 8
    for x,y,target in zip(coords[::2], coords[1::2], [[14,0],[-11.4,27.2],[-25.6,12.8],[-8.8,-14.6]], strict=True):
        assert math.dist([.981*x-.013*y, .994*y], target) < 1e-9
    assert (await call("calculate", expression="[1,2,3,4]"))["result"] == [1,2,3,4]
    assert (await call("calculate", expression=str([2]*300)))["result"] == [2]*300
    # One batch of four drilling triples, wrapped by the model in an extra
    # list. Preserve its grouping and evaluate the signs exactly as supplied.
    batch = ("[[(14/0.981, 0, 4.94), ( (-11.4+0.013*27.2/0.994)/0.981, 27.2/0.994, 5.74), "
             "( (-25.6+0.013*12.8/0.994)/0.981, 12.8/0.994, 6.44), "
             "( (-8.8-0.013*(-14.6/0.994))/0.981, -14.6/0.994, 7.84)]]")
    group, = (await call("calculate", expression=batch))["result"]
    assert len(group) == 4 and [d for x,y,d in group] == [4.94,5.74,6.44,7.84]
    for i,(x,y,_) in enumerate(group):
        assert abs(y-coords[2*i+1]) < 1e-9
        assert abs(x-(coords[2*i] if i<3 else (-8.8-.013*y)/.981)) < 1e-9
    assert (await call("calculate", expression="[[[1,2]]]"))["result"] == [[[1,2]]]
    for bad in ("[]", "(0,)", "1,234", str([2]*301), "[(1,2),3]", "[[1,2],[1,2,3]]", "[[[]]]",
                "["*7+"1,2"+"]"*7, "[[[1,2]],[[3,4],[5,6]]]", "[[1,2]]*2", "[[(1,2),(3,4/0)]]",
                "['1',2]", "(True,2)", "(3,1/0)", "(3,1e999)", "(1,2**5000)", "(0,sqrt(-1))",
                "(os.getcwd(),1)", "(2,3)[0]", "[1,2]*100000000", "(1,2)+(3,4)",
                "abs((-1,2))", "[i for i in range(2)]", str([[1, 2]]*101)):
        await reject("calculate", expression=bad)
    assert (await call("calculate", expression="(sqrt(25),-2)"))["result"] == [5, -2]
    print("PASS scalar math, coordinate replay, batches, invalid inputs and recovery")

    old = await call("check_fit", part_mm=[20,30,9], space_mm=[22,32,10], clearance_per_side_mm=.4)
    assert old == dict(remaining_xyz_mm=[1.2,1.2,.2], fits=True, per_side_available_mm=[1,1,.5],
                       limiting_axes=["Z"], minimum_space_mm=[20.8,30.8,9.8], scope="Aligned bounding boxes only")
    cases = [
        ([71.8,32.5], [75.1,37.2], .35, 3.15, [.18,.16], [.24,.21], [.28,.19],
         [73.6659,36.5660], [-.0330,-.3280], [3.0186,2.6150], [.0659,.6560], False),
        ([83.6,27.4], [86.2,33.1], .42, 1.95, [.22,.14], [.16,.23], [.2,.31],
         [84.7086,30.3762], [.0457,.5169], [2.1637,2.6667], [0,0], True),
    ]
    for part, space, gap, yaw, pt, st, drift, spans, margins, limits, increases, fits in cases:
        row = await call("check_fit", part_mm=part, space_mm=space, clearance_per_side_mm=gap,
                         yaw_deg=yaw, part_tolerance_mm=pt, space_tolerance_mm=st, center_drift_mm=drift)
        assert row["fits"] == fits
        assert math.dist(row["max_span_mm"], spans) < .0001
        assert math.dist(row["margin_per_side_mm"], margins) < .0001
        assert math.dist(row["increase_space_mm"], increases) < .0001
        assert math.dist(list(row["axis_yaw_limits_deg"].values()), limits) < .0001
        assert abs(row["max_yaw_deg"] - min(limits)) < .0001
    peak = await call("check_fit", part_mm=[3,4], space_mm=[4.8,5], yaw_deg=90)
    assert not peak["fits"] and peak["max_span_mm"] == [5,5] and peak["axis_yaw_limits_deg"]["Y"] == 90
    exact = await call("check_fit", part_mm=[3,4], space_mm=[3,4])
    assert exact["fits"] and exact["remaining_xy_mm"] == [0,0] and exact["max_yaw_deg"] == 0
    for yaw in (1.25, 34, 79, 173):
        sweep = await call("check_fit", part_mm=[13,7], space_mm=[14,14], yaw_deg=yaw)
        # Independently sweep all four corners, including angles after a maximum.
        angles = [math.radians(yaw * i / 4096) for i in range(4097)]
        for i, (a,b) in enumerate(((13,7),(7,13))):
            sampled = max(abs(a*math.cos(t)) + abs(b*math.sin(t)) for t in angles)
            assert abs(sweep["max_span_mm"][i] - sampled) < .000002
            limit = math.radians(sweep["axis_yaw_limits_deg"]["XY"[i]])
            assert abs(a*math.cos(limit) + b*math.sin(limit) - 14) < 1e-8
    z = await call("check_fit", part_mm=[3,4,6], space_mm=[6,6,6], center_drift_mm=[0,0,.1])
    assert z["max_yaw_deg"] is None and not z["fits"] and z["limiting_axes"] == ["Z"]
    for bad in (dict(yaw_deg=-1), dict(part_tolerance_mm=[3,0]), dict(space_tolerance_mm=[0,-.5]),
                dict(center_drift_mm=[0]), dict(center_drift_mm=[0,0,0])):
        await reject("check_fit", part_mm=[3,4], space_mm=[6,6], **bad)
    assert "yaw_deg" in await reject("check_fit", part_mm=[3,4], space_mm=[4.8,5], yaw=90)
    assert "check_fit" in await reject("inspect_cad", file="plate", yaw_deg=45)
    print("PASS legacy XYZ, both yaw cases, interior maxima, impossible Z and bad tolerances")

    rows = [[-19,-12,4.3], [17,-13,5.2], [12,14,6.5], [-15,11,7.2]]
    transform = dict(flip_x=True, cos_sin=[.8,.6], translate_mm=[7,-4],
                     process_matrix=[[.992,.017],[0,.985]], diameter_add_mm=.18)
    plate = dict(width=102, depth=76, height=7, radius=6, holes=rows, hole_transform=transform)
    duplicate = await reject("build_cad", kind="plate", parameters=plate, hole_transform={"flip_y": True})
    assert "inside parameters" in duplicate
    assert "extra fields" in await reject("build_cad", kind="plate", parameters=dict(plate, thickness=4))
    assert "Missing radius" in await reject("build_cad", kind="plate",
                                            parameters={k:v for k,v in plate.items() if k!="radius"})
    assert "inside parameters" in await reject("build_cad", kind="plate", parameters=plate, flip_x=True)
    for bad in (dict(flip_y="false"), dict(rotate_deg=10, cos_sin=[1,0]), dict(cos_sin=[1,1]),
                dict(process_matrix=[[1,1],[2,2]]), dict(translate_mm=[1]), dict(shear=1),
                dict(diameter_add_mm=-5)):
        await reject("build_cad", kind="plate", parameters=dict(plate, hole_transform=bad))
    assert not list(w.OUT.iterdir())
    assert math.dist(cad_math.transform_holes([[4,2,3]], dict(flip_y=True, rotate_deg=90))[0], [2,4,3]) < 1e-9
    skew = dict(process_matrix=[[.99,.03],[-.02,1.01]])
    for (x,y,d), wanted in zip(cad_math.transform_holes(rows, skew), rows, strict=True):
        assert math.dist([.99*x+.03*y, -.02*x+1.01*y, d], wanted) < 1e-9
    rejected = await reject("build_cad", kind="plate",
                            parameters=dict(plate, hole_transform=dict(translate_mm=[50,0])))
    assert "Edge too close" in rejected and not list(w.OUT.iterdir())
    result = await call("build_cad", kind="plate", parameters=plate)
    folder = Path(result["folder"])
    assert json.loads((folder.parent/"source-spec.json").read_bytes()) == plate
    assert json.loads((folder.parent/"spec.json").read_bytes()) == result["parameters"]
    assert "hole_transform" not in result["parameters"]
    assert result["parameters"]["holes"] == json.loads((folder/"checks.json").read_bytes())["parameters"]["holes"]
    subprocess.run([str(w.CAD), "-I", "-B", str(Path(__file__).resolve()), "--probe", str(folder/"plate.step")],
                   check=True, timeout=110)
    # Opposite shear and rotation. Forward-map the CAD result to
    # the independently calculated finished centers from the original XY calls.
    jig = dict(width=108, depth=80, height=8, radius=9,
               holes=[[-16,13,4.7],[21,9,5.5],[18,-11,6.2],[-14,-14,7.6]],
               hole_transform=dict(flip_x=True, cos_sin=[.6,-.8], translate_mm=[-6,5],
                                   process_matrix=[[.981,-.013],[0,.994]], diameter_add_mm=.24))
    supplied = dict(width=108, depth=80, thickness=8, corner_radius=9, holes=jig["holes"])
    second = await call("build_cad", kind="plate", parameters=supplied, hole_transform=jig["hole_transform"])
    assert json.loads((Path(second["folder"]).parent/"source-spec.json").read_bytes()) == jig
    finished = [[14,0,4.7],[-11.4,27.2,5.5],[-25.6,12.8,6.2],[-8.8,-14.6,7.6]]
    for (x,y,d), target in zip(second["parameters"]["holes"], finished, strict=True):
        assert math.dist([.981*x-.013*y, .994*y, d-.24], target) < 1e-9
    assert second["folder"] != result["folder"] and (folder/"plate.step").is_file()
    print("PASS transformed plate, clearance rejection, STEP centers and diameters, STL and replayable specs")


async def main():
    assert __debug__
    logging.disable(logging.CRITICAL)
    backend = w.server._lowlevel_server
    with tempfile.TemporaryDirectory() as tmp, patch.object(w, "BOX", Path(tmp).resolve()/"Inbox"), \
            patch.object(w, "OUT", Path(tmp).resolve()/"Results"):
        w.BOX.mkdir()
        w.OUT.mkdir()
        async with create_client_server_memory_streams() as (cin, cout):
            task = asyncio.create_task(backend.run(*cout, backend.create_initialization_options()))
            try:
                async with ClientSession(*cin, read_timeout_seconds=140) as client:
                    await exercise(client)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(main())
