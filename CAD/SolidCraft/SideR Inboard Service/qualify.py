"""Check the native bypass, protected geometry and the shoulder staging deltas."""
import json
from pathlib import Path

from explore import (WORK, V, Part, RIGHT, STATOR, ROTOR, LID, PINION, GEAR, CAP, KEEPER,
                     FASTENERS, common, bounds, read, transformed)
from sweep import EPS, axis_gap, cover_bounds, evaluate_pair, space, volume_fidelity
from web import box, record, AXIS_Y, AXIS_Z

ROOT = Path(__file__).resolve().parents[2]
OUTPUTS = ROOT / "outputs"


def read_json(path):
    return json.loads(path.read_text())


def run():
    source = read("installed", RIGHT)
    candidate = Part.read(str(WORK/"landed-right-frame.step"))
    portable = Part.read(str(WORK/"upper-frame.brep"))
    measurements = read_json(WORK/"bypass-landed.json")["measurements"]
    native_fidelity = volume_fidelity(candidate,measurements[RIGHT])
    assert abs(candidate.Volume-portable.Volume)<.003
    assert len(candidate.Solids)==1 and candidate.isValid()
    difference_portable_native = (candidate.cut(portable).Volume,portable.cut(candidate).Volume)
    assert max(difference_portable_native)<.003
    added = portable.cut(source).removeSplitter()
    removed = source.cut(portable).removeSplitter()
    influence = {
        "four bridge pilots and receiver joint": ((-1,-67,-13),(11,-55,13)),
        "lower right platform foot reference": ((40.25,5,-77.01),(47,12.3,-76.99)),
        "upper Main registers and loaded beds": ((-.1,-88,8),(76.8,55,96)),
        "right outer shoulder face and cap rails": ((66,-57,-60),(87,57,62)),
        "original stator interrupted lobe witness": ((-.1,-45.44,-33.2),(.54,-2.73,-23.8)),
        "left and right pole interface reserve": ((-12,-72,-36), (12,-37,36)),
        "V3 keeper tool volume": ((.53,-52.43,-77.2),(7.19,4.28,-22.2)),
        "battery right receiver": ((30.7,14.5,-57.8),(37.1,21.2,-43.3)),
    }
    protected = {k:{"removed_mm3":common(removed,box(*bounds_)),
                    "added_mm3":common(added,box(*bounds_))}
                 for k,bounds_ in influence.items()}
    assert all(max(p.values())<=EPS for p in protected.values()),protected
    rib = Part.read(str(WORK/"upper-web.step"))
    # Measure normal cross-sections through both side legs and the upper span.
    sections = {}
    # Simple 0.01 mm slabs also confirm the nominal limiting member areas.
    for name,(lo,hi) in {
        "negative-Y upright":((49,-34,-29.005),(60,-26,-28.995)),
        "positive-Y upright":((49,-22,-29.005),(60,-15,-28.995)),
        "crossbar":((49,AXIS_Y-.005,-25),(60,AXIS_Y+.005,-16)),
    }.items():
        sections[name] = common(rib,box(lo,hi))/.01
    assert min(sections.values())>17.99, sections
    cap = read("installed",CAP)
    cap_leg = evaluate_pair(added,(-4.01,0,0),cap,
                            cover_bounds(space(bounds(added)),(-4.01,0,0)),space(bounds(cap)))
    cap_pinion = evaluate_pair(read("installed",PINION),(-24,0,0),cap,
                               ((38,-31.09,-33.754),(74,-17.088,-19.752)),space(bounds(cap)))
    cap_rotor=Part.makeCylinder(2.500001,45,V(24,AXIS_Y,AXIS_Z),V(1,0,0))
    gear_rotor=Part.makeCylinder(2.500001,35,V(34,AXIS_Y,AXIS_Z),V(1,0,0))
    guard=Part.read(str(OUTPUTS/"motor-62-220mm-v2-sliding-seam/seam-keepout.brep"))
    shield = read("installed","CNCShield1OpenTray")
    shield_leg = evaluate_pair(shield,(0,-56,-56),added,
                               cover_bounds(space(bounds(shield)),(0,-56,-56)),space(bounds(added)))
    result={
        "native_frame_comparison_mm3":difference_portable_native,
        "native_fidelity":native_fidelity,
        "connected_right_frame":record(candidate),
        "protected_mesh_register_and_support_regions":protected,
        "platform_foot_common_before_and_after_mm3":[common(s,box(*influence["lower right platform foot reference"]))
                                                    for s in (source,portable)],
        "plate_sections_mm2":sections,
        "initial_cap_release_vs_new_web":cap_leg,
        "cap_axial_release_vs_retained_pinion":cap_pinion,
        "cap_axial_release_vs_retained_rotor_cylinder_mm3":common(cap,cap_rotor),
        "new_web_vs_Shield1_original_service":shield_leg,
        "new_web_vs_V2_shell_keepout_mm3":common(guard,added),
        "stator_lobe_failure_control_preserved_mm3":common(portable,transformed(read("installed",STATOR),(-6.4,0,0))),
    }
    report = WORK/"qualification.json"
    report.write_text(json.dumps(result,indent=2)+"\n")
    print("Protected regions and shoulder cap checked",flush=True)
    result["gear_axial_release_vs_retained_rotor_cylinder_mm3"]=common(read("installed",GEAR),gear_rotor)
    report.write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    run()
