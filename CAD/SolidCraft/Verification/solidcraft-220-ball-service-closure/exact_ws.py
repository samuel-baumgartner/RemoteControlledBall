"""Certify the two modeled generic switch pockets from the saved native bytes."""
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile
import sys

from exact_left import Part, V, bounds, box, check, moved, volume
from focused_occt import Operands
from integrate import WORK, digest, doc, read, write

PREVIOUS = Path(__file__).resolve().parents[1]/"solidcraft-220-ball-integrated"
SWITCHES = (("SwitchPlunger","InstalledPiece221","InstalledPiece222",-1),
            ("SwitchPlunger001","InstalledPiece215","InstalledPiece223",1))
CRADLE = "InstalledPiece327"
LEGACY = PREVIOUS.parent/"compact-elbow/Ball_v8_compact_elbows.FCStd"
PREDECESSOR = PREVIOUS.parent/"motor-62-220mm-screwless-integrated-review/Ø220-V2-Left-Pitch-WS-REVIEW.FCStd"


def legacy_lineage():
    def inspect(path):
        with ZipFile(path) as archive:
            return ElementTree.fromstring(archive.read("Document.xml"))
    recorded = {"switch_size":6., "switch_body_height":3.2, "switch_plunger_diameter":3.3,
                "switch_plunger_height":1., "endstop_approach":.4}
    values = {p.get("name"):float(p.find("Float").get("value")) for p in inspect(LEGACY).findall(".//Property")
              if p.get("name") in recorded}
    assert values == recorded
    law = {p:f"{sign} * Motion.WS >= 90 deg ? 0.39 mm : 0 mm" for p,_,_,sign in SWITCHES}
    got = {obj.get("name"):expr.get("expression") for obj in inspect(PREDECESSOR).findall(".//ObjectData/Object")
           if obj.get("name") in law for expr in obj.findall(".//Expression")
           if expr.get("path")==".Placement.Base.z"}
    assert got == law
    return {"legacy_archive_sha256":digest(LEGACY),"generic_switch_nominal_parameters_mm":values,
            "predecessor_archive_sha256":digest(PREDECESSOR),"archived_endpoint_law":got}


def lineage(baseline, candidate):
    old = {r["id"]:r for r in doc(baseline)["features"]}
    new = {r["id"]:r for r in doc(candidate)["features"]}
    assert all(old[i] == new[i] for i in (1236,1239,1449,1452,42020,42021))
    assert set(r["name"] for r in new.values()
               if r["id"] in (43006,43008)) == {
                   "WS | InstalledPiece221 6 mm switch plunger pocket",
                   "WS | InstalledPiece215 6 mm switch plunger pocket"}
    return [new[i] for i in (42020,42021)]


def main(baseline, candidate, out):
    lineage_rows = lineage(baseline,candidate)
    original = Operands(baseline)
    data = read(PREVIOUS/"receipts/ws-continuous-strike.json")
    sealed_trial = read(PREVIOUS/"receipts/ws-housing-pocket-trial.json")
    result = {
        "archive_sha256":digest(candidate),"old_archive_sha256":digest(baseline),
        "generic_housing_nominal_mm":[6.,6.,3.2],"full_signed_domain_deg":[-90.,90.],
        "plunger_stroke_mm":.39,"source_native_stroke_rows":lineage_rows,
        "source_exact_cradle_certificate_sha256":digest(PREVIOUS/"receipts/ws-continuous-strike.json"),
        "sealed_pocket_trial_sha256":digest(PREVIOUS/"receipts/ws-housing-pocket-trial.json"),
        "predecessor_and_nominal_source":legacy_lineage(),
        "pairs":{},
    }
    cradle = original[CRADLE]
    for p,h,k,sign in SWITCHES:
        stock, plunger, keeper = [original[n] for n in (h,p,k)]
        current = Part.read(str(WORK/f"final-{h}.step"))
        assert current.isValid() and current.isClosed() and len(current.Solids)==1
        lo,hi = bounds(plunger)
        x,y = sealed_trial["pairs"][p]["test_pocket_axis_origin_mm"][:2]
        tool = Part.makeCylinder(1.67,1.92,V(x,y,23.54))
        expected = stock.cut(tool).removeSplitter()
        assert expected.isValid() and len(expected.Solids)==1
        error = [volume(a.cut(b)) for a,b in ((current,expected),(expected,current))]
        assert max(error) < 2e-6,error
        take = stock.cut(current)
        hull_delta = max(abs(a-b) for l,r in zip(bounds(stock),bounds(current),strict=True)
                         for a,b in zip(l,r,strict=True))
        assert hull_delta < 2e-6
        retained_outside = volume(take.cut(tool))
        added = volume(current.cut(stock))
        assert max(retained_outside,added) < 2e-6
        # The cuts can affect only the cylindrical aperture and the internal
        # guide depth. Compare each original external face outside a 2 µm
        # guard around the cut, including all integral lead surfaces.
        guard = Part.makeCylinder(1.670002,1.920004,V(x,y,23.539998))
        faces = Part.makeCompound(current.Faces)
        surface_loss = []
        for f in stock.Faces:
            rest = f.cut(guard)
            if rest.Area < 1e-7:
                continue
            surface_loss.append(abs(rest.Area-rest.common(faces).Area))
        assert max(surface_loss) < 2e-6, surface_loss

        cover = Part.makeCylinder(1.650002,hi[2]-lo[2]+.39+4e-6,V(x,y,lo[2]-2e-6))
        rest = (volume(plunger.cut(cover)),volume(moved(plunger,(0,0,.39)).cut(cover)))
        assert max(rest)<2e-8
        assert volume(cover.common(current))<2e-8
        cover_gap = cover.distToShape(current)[0]
        assert cover_gap > .01999, cover_gap
        stock_end = check(moved(plunger,(0,0,.39)),stock)
        assert 3.33<stock_end["overlap_mm3"]<3.34
        end_cradle = moved(cradle,(0,0,0),90*sign)
        near = end_cradle.common(box((lo[0]-.15,lo[1]-.15,lo[2]-.15),
                                     (hi[0]+.15,hi[1]+.15,hi[2]+.55)))
        assert near.isValid()
        endpoint_plunger = moved(plunger,(0,0,.39))
        new_common = volume(near.common(endpoint_plunger))
        endpoint_gap = near.distToShape(endpoint_plunger)[0]
        assert new_common<2e-8 and endpoint_gap<2e-6, (new_common,endpoint_gap)
        old_keeper = stock.distToShape(keeper)[0]
        new_keeper = current.distToShape(keeper)[0]
        assert abs(old_keeper-.25)<2e-6 and abs(new_keeper-.25)<2e-6
        assert volume(current.common(keeper))<2e-8
        sealed = data["continuous"][p]
        for peer in (p,h,k):
            assert not sealed["continuous_cells"]["cradle vs "+peer]["unresolved"]
        assert not sealed["continuous_cells"][p+" vs "+k]["unresolved"]
        endpoint = sealed["cradle_endpoint_contact_zone"]
        assert endpoint["common_above_endpoint_plane_mm3"]<2e-8
        assert endpoint["separation_rate_floor_mm_per_degree"]>endpoint["lead_in_rate_mm_per_degree"]
        result["pairs"][p] = {
            "housing":h,"keeper":k,"pocket_diameter_mm":3.34,"tool_bounds_mm":bounds(tool),
            "housing_material_removed_mm3":volume(take),"outside_tool_loss_mm3":retained_outside,
            "added_housing_material_mm3":added,"max_preserved_surface_area_residual_mm2":max(surface_loss),
            "outer_bbox_max_change_mm":hull_delta,"native_analytic_difference_mm3":error,
            "old_endpoint_positive_overlap_mm3":stock_end["overlap_mm3"],
            "full_linear_stroke_and_reverse_guard_mm":cover_gap,
            "keeper_gap_mm":[old_keeper,new_keeper],"cradle_endpoint_deg":90*sign,
            "cradle_endpoint_solid_overlap_mm3":new_common,"cradle_endpoint_gap_mm":endpoint_gap,
            "cradle_full_angles":"Rebound unchanged exact cradle, actuator and keeper proof. Reduced housing is a subset of the former certified housing.",
        }
        print("WS nominal guide",p,result["pairs"][p],flush=True)
    write(out,result)


if __name__=="__main__":
    main(*(Path(s) for s in sys.argv[1:]))
