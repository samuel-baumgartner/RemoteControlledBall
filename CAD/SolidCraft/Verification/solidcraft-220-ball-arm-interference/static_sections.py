"""Reconcile the four static commons with the source cap, pilot and bearing geometry."""
from math import pi

from native_scope import FIT, MERGE, MODEL
from current import WORK, digest, law, mode_doc, read, reduced, write
from geometry_check import Part, V, bounds, common, compact_exact, shape, volume


def cylinder(sign, yz, start, end, radius):
    return Part.makeCylinder(radius, end-start, V(sign*start, *yz), V(sign, 0, 0))


def axial_ranges(obj, sign):
    return sorted(sorted([sign*x.BoundBox.XMin, sign*x.BoundBox.XMax]) for x in obj.Solids)


def intersects(obj, sign, yz, start, end, radius):
    return volume(common(obj, cylinder(sign, yz, start, end, radius)))


def cylinders(obj, sign):
    result = []
    for face in obj.Faces:
        s = face.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Axis.x) > .999999:
            result.append({"radius_mm": s.Radius, "yz_mm":[s.Center.y, s.Center.z],
                           "outward_x_mm":sorted([sign*face.BoundBox.XMin, sign*face.BoundBox.XMax])})
    return sorted(result, key=lambda x: (x["outward_x_mm"],x["radius_mm"]))


def face_reaction(first, second, sign, x):
    def faces(obj):
        return [f for f in obj.Faces if isinstance(f.Surface, Part.Plane)
                and max(abs(f.BoundBox.XMin-sign*x), abs(f.BoundBox.XMax-sign*x)) < 1e-6]
    return sum(f.common(g).Area for f in faces(first) for g in faces(second))


def evaluate():
    tag = "arm-neutral"
    labels = read(MERGE)["all_body_recipes"]
    by_label = {r["label"]: n for n,r in labels.items() if n in read(WORK/f"{tag}.json")["home"]}
    laws,_,_ = law(mode_doc())
    archived = read(FIT/"receipts/current-inventory.json")["bodies"]
    output = {}
    for side, sign in (("R",1),("L",-1)):
        names = [by_label[n] for n in (f"GArm{side}", f"Cord_shaft_cap_{side}",
                 f"Cord_shaft_bearing_{side}", f"Cord_root_steel_shaft_{side}",
                 f"Cord_shaft_cap_bolt_1_{side}", f"Cord_shaft_cap_bolt__1_{side}", f"Cord_root_extension_{side}")]
        host, cap, bearing, shaft, bolt1, bolt2, capstan = [shape(tag,n) for n in names]
        bolts = (bolt1,bolt2)
        assert all(archived[n]["role"] == "installed" for n in names)
        assert all(reduced(laws[names[0]],laws[n]) == ((),()) for n in [names[1], names[2], *names[4:6]])
        per_bolt = []
        for n, bolt in zip(names[4:6], bolts, strict=True):
            section = cylinders(bolt,sign)
            assert len(section) == 2
            shaft_band, head_band = section
            yz = shaft_band["yz_mm"]
            assert abs(shaft_band["radius_mm"]-1)<1e-7 and abs(head_band["radius_mm"]-1.9)<1e-7
            screw_pair, c = compact_exact(host,bolt)
            assert c is not None and abs(screw_pair["overlap_mm3"]-2.1794799034279)<1e-7
            p = sorted((archived[k]["feature_id"] for k in (n,names[0])))
            matching = {}
            for k, obj in (("housing",host), ("cap",cap),("bearing",bearing),("shaft",shaft)):
                matching[k] = [row for row in cylinders(obj,sign) if
                               max(abs(a-b) for a,b in zip(row["yz_mm"],yz))<1e-6]
            pilot = next(row for row in matching["housing"] if abs(row["radius_mm"]-.85)<1e-6)
            lo, hi = pilot["outward_x_mm"]
            permitted = cylinder(sign, yz, lo, hi, 1).cut(cylinder(sign, yz, lo-.1, hi+.1, .85))
            excess = volume(c.cut(permitted))
            actual_core = intersects(host, sign, yz, lo,128.05,.84)
            overlong_core = intersects(host, sign, yz, lo-.05,128.05,.84)
            head_common = intersects(host,sign,yz,128,130,1.9)
            short_tip = 125.0
            shorter = bolt.cut(cylinder(sign,yz,123.9,short_tip,1.01))
            short_common = volume(common(host,shorter))
            short_engagement = max(0.,hi-max(lo,short_tip))
            source_c = Part.read(str(FIT/"geometry"/f"garm-{p[0]}-{p[1]}-common.brep"))
            assert abs(volume(source_c)-volume(c)) < 1e-7
            assert abs(volume(common(source_c,c))-volume(c)) < 1e-7
            core_material = axial_ranges(common(host,cylinder(sign,yz,122,131,.1)),sign)
            assert max(excess, actual_core, head_common) < 1e-7 and overlong_core > .1
            cap_area = face_reaction(bolt,cap,sign,128)
            assert cap_area > 7 and volume(common(cap,bolt)) < 1e-7
            # Continuous union of the two coaxial cylinders under withdrawal
            # and its reverse. The capstan is removed first in source service.
            leg = cylinder(sign,yz,124.,144.,1.).fuse(cylinder(sign,yz,128.,146.,1.9))
            withdrawal = {label:volume(common(leg,body)) for label,body in
                          (("cap",cap),("bearing",bearing),("shaft",shaft),("capstan_at_neutral",capstan))}
            withdrawal["housing_outside_as_modeled_thread_mm3"] = volume(common(leg,host).cut(permitted))
            assert max(withdrawal[k] for k in ("cap","bearing","shaft","housing_outside_as_modeled_thread_mm3")) < 1e-7
            assert withdrawal["capstan_at_neutral"] > 0
            per_bolt.append({"pair_id":f"{p[0]}:{p[1]}", "name":n, "label":labels[n]["label"],
                "section":section, "matching_cylinders":matching, "archived_common":screw_pair,
                "pilot_outward_x_mm":[lo,hi], "clear_root_core_radius_mm":.84,
                "root_core_occupied_mm3":actual_core, "head_overlap_mm3":head_common,
                "overlong_0p05_positive_control_occupied_core_mm3":overlong_core,
                "tip_to_blind_floor_nominal_gap_mm":lo-shaft_band["outward_x_mm"][0],
                "tip_to_housing_axial_face_reaction_mm2":face_reaction(bolt,host,sign,lo),
                "annulus_model_mm3":pi*(1-.85**2)*(hi-lo),
                "outside_intended_thread_envelope_mm3":excess,
                "housing_center_material_outward_x_mm":core_material,
                "geometric_thread_engagement_mm":hi-lo,
                "bolt_to_cap_underhead_reaction_mm2":cap_area,
                "outward_and_reverse_16_mm_local_territory":withdrawal,
                "counterfactual_shorter_shank":{"outward_tip_x_mm":short_tip,
                    "geometric_thread_engagement_mm":short_engagement,
                    "housing_common_mm3":short_common},
                "cap_solid_common_mm3":volume(common(cap,bolt)),
                "bearing_solid_common_mm3":volume(common(bearing,bolt)),
                "shaft_solid_common_mm3":volume(common(shaft,bolt))})
        assert volume(common(*bolts)) < 1e-7 and per_bolt[0]["section"] != per_bolt[1]["section"]
        output[side] = {"bodies":{n:{"feature_id":archived[n]["feature_id"], "label":labels[n]["label"],
                                   "role":archived[n]["role"]} for n in names},
            "bolts":per_bolt,"bolt_axes_separation_mm":(sum((a-b)**2 for a,b in zip(
                per_bolt[0]["section"][0]["yz_mm"],per_bolt[1]["section"][0]["yz_mm"])))**.5,
            "cap_to_bearing_axial_reaction_mm2":face_reaction(cap,bearing,sign,126.5),
            "bearing_to_housing_axial_reaction_mm2":face_reaction(bearing,host,sign,123.5),
            "cap_to_housing_outer_plane_reaction_mm2":face_reaction(cap,host,sign,126.5),
            "cap_to_housing_common_mm3":volume(common(cap,host)),
            "cap_to_bearing_common_mm3":volume(common(cap,bearing))}
    write(WORK/"static-cap-bolts.json",{"archive_sha256":digest(MODEL), "operating":output,
        "disposition":"Four distinct installed M2x4 source-bearing cap screws. Exact commons wholly in native D2/D1.7 modeled thread envelopes. CAD source intent only. The as-modeled screw tip meets the blind pilot floor. A drill-point/runout allowance and actual thread engagement, underhead seating, preload and pull-out require hardware qualification."})


if __name__ == "__main__":
    evaluate()
