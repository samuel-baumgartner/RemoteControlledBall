"""Screen a localized relief for a Main-first rigid bench order."""
from pathlib import Path
import sys
from shapely.geometry import MultiPoint

from checkpoint import App, Part, V, X, Y, Z, bounds, box, cyl, hits, moved, read_stock, receipt, save, select, single, stage_shape
from combined import delta_parts, merge
from drawer import continuous_face_bound
from hand import MOTOR
from main import BENCH_PEERS


def prism(shape,at,start,end,pad):
    section = max(shape.slice(X,at),key=lambda w:w.Length)
    polygon = MultiPoint([(v.Point.y,v.Point.z) for v in section.Vertexes]).convex_hull
    coordinates = polygon.buffer(pad,join_style="mitre").exterior.coords
    f = Part.Face(Part.makePolygon([V(start,y,z) for y,z in coordinates]))
    return f.extrude((end-start)*X)


def main(output):
    doc,stock = read_stock()
    App.closeDocument(doc.Name)
    hand,holder,pitch = delta_parts(stock)
    ground,_ = merge()
    old = stage_shape("MainDrawerHandReliefTrial")
    hcap = hand["HandRPart"]
    pcap = stock["PitchRPart"]
    cuts = [prism(hcap,31.,2.,59.46,.18),prism(pcap,31.,2.,59.46,.065)]
    cut = old.cut(cuts).removeSplitter()
    protect = {}
    for y,z in ((10.,28.8),(9.4,54.15)):
        old_register = old.common(cyl(41.80,46.15,3.20,y,z))
        protect[str(z)] = round(old_register.cut(cut).Volume,7)
    probe = {}
    for key,lo,hi,r in (
        ("thread_1p52",42.54,44.64,1.52),("thread_1p9",42.54,44.64,1.9),
        ("thread_2p5",42.54,44.64,2.5),
        ("pilot_2p03",44.64,46.15,2.03),("pilot_2p45",44.64,46.15,2.45),
        ("pilot_2p75",44.64,46.15,2.75)):
        material = old.common(cyl(lo,hi,r,9.4,54.15))
        removed = material.cut(cut)
        probe[key] = {"nominal_material_mm3":round(material.Volume,7),
                      "removed_mm3":round(removed.Volume,7),"removed_bounds_mm":bounds(removed)
                      if removed.Solids else None}
    proof = {"original_register_local_stock_loss_mm3":protect,
             "upper_native_register_loss_sections":probe,
             "modified_drawer_solid_count":len(cut.Solids),"modified_drawer_valid":cut.isValid(),
             "local_loss_mm3":round(old.Volume-cut.Volume,6)}
    receipt(output,"drawer_candidate_local",proof)
    if len(cut.Solids)==1 and cut.isValid():
        other = (select(stock,BENCH_PEERS) | {"ground":ground} |
                 {n:s for n,s in hand.items() if n in MOTOR or n in ("HandRPart018","HandRPart019","HandRPart010")} |
                 holder | pitch | select(stock,("PitchRPart","PitchRPart001","PitchRPart002","PitchRPart004",
                                                 "PitchRPart005","PitchRPart012")))
        proof["direct_with_both_actuators_in"] = continuous_face_bound(cut,-75.*X,other)
        proof["negative_x_stock_loss"] = round(old.common(box(-2.,0.,-99.,99.,0.,99.)).cut(cut).Volume,8)
        if all(v < .00001 for v in protect.values()) and not proof["direct_with_both_actuators_in"]["unresolved"]:
            proof["reopened"] = save(output,{"MainDrawerOrderedReleaseTrial":cut})
    receipt(output,"drawer_candidate",proof)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
