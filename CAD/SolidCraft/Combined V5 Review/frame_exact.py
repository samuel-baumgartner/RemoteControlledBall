"""Rebuild the exact stable-753 stack from the verified V4 transfer source."""
import sys
from pathlib import Path

OWN = Path(__file__).resolve().parent
WS = OWN.parent / "solidcraft-220-v4-ws-clearance"
V4 = OWN.parent / "solidcraft-220-v4-combined-service"
sys.path.insert(0, str(WS))
from portability import apply, evaluated_frame, load, metric, tools, WORK, read, write


def portable_assets():
    return {name: load(WS / f"{name}.step") for name in tools()}


def build():
    stock = evaluated_frame()
    battery = load(V4 / "battery-exit-relief-cutter.step")
    before = stock.cut(battery).removeSplitter()
    pinned = read(V4 / "receipts" / "battery-exit-occt.json")
    assert before.isValid() and len(before.Solids) == 1
    assert abs(stock.Volume - before.Volume - pinned["removed_mm3"]) < .002
    assert abs(before.Volume - pinned["after_mm3"]) < .002
    assets = portable_assets()
    after, report = apply(before, assets)
    assert after.isValid() and len(after.Solids) == 1
    assert after.common(battery).Volume < .000002
    separation = {name: battery.distToShape(shape)[0] for name, shape in assets.items()}
    assert min(separation.values()) > .001
    before.exportBrep(str(WORK / "frame-753-before.brep"))
    after.exportBrep(str(WORK / "frame-753-after.brep"))
    after.exportStep(str(WORK / "frame-753-after.step"))
    write(WORK / "frame-stack.json", {
        "source_id": 753, "input": metric(before), "output": report,
        "preserved_battery_relief_mm3": stock.Volume - before.Volume,
        "post_stack_material_inside_battery_cutter_mm3": after.common(battery).Volume,
        "battery_tool_separation_mm": separation,
    })


if __name__ == "__main__":
    if len(sys.argv) == 3:
        source, destination = map(Path, sys.argv[1:])
        assert source.is_file() and not destination.exists()
        body, report = apply(load(source), portable_assets())
        body.exportBrep(str(destination))
        import json
        print(json.dumps(report))
    else:
        assert len(sys.argv) == 1
        build()
