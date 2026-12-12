"""Apply the qualified installed carrier clearance at the existing inboard M3 anchor."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
BASE = OWN.parent/"solidcraft-220-ball-service-closure"
DUAL = OWN.parent/"solidcraft-220-ball-dual-path"
sys.path.insert(0,str(BASE))
from native_geometry import Session, dump, inspected, projection
from integrate import WORK, archive, digest, doc, read, write

ANCHOR = "HandLAnchorScrew"
CARRIER = "HandLPart031"
GAUGE = "HandL inboard anchor head diameter gauge"
RADIUS = 2.53


def build(source, output, mapping=None):
    d = doc(source)
    seed = next(
        f for f in d["features"] if f.get("body_names")==[ANCHOR])
    assert seed["id"]==540 and seed["component"]==538
    start = d["next_id"]
    assert start == 43019
    features = [
        dict(id=start,type="cylinder",name=GAUGE,body_names=[GAUGE],component=538,
             base=[-44.75,-1.2,36.],axis=[0.,1.,0.],radius=str(RADIUS),
             height="11.90",operation="new_body",param_names=["d95010","d95011"],suppressed=False),
        dict(id=start+1,type="combine",name="HandL inboard M3 | turn head to Ø5.06 mm",
             target=ANCHOR,tools=[GAUGE],operation="intersect",keep_tools=False,suppressed=False),
    ]
    index=d["features"].index(seed)+1
    d["features"][index:index]=features
    d["next_id"]=start+len(features)
    d["metadata"]["com.rcball.integration"]["HandL_inboard_anchor_head"] = (
        "Trim inboard M3 head diameter to Ø5.06 mm for fixed carrier clearance. The original shaft "
        "and underhead datum remain. Thread fit, actual clamping seat and physical torque are open.")
    archive(output,d,[source])
    old=doc(source)
    after=doc(output)
    revised={f["id"]:f for f in after["features"]}
    assert all(revised[f["id"]]==f for f in old["features"])
    assert {k for k in old if old[k]!=after[k]} == {"features","next_id","metadata"}
    if mapping is not None:
        mapping = Path(mapping)
        parent=read(DUAL/"source-map.json")
        parent["removable_supports_checkpoint"]={"source_archive_sha256":digest(source),
            "candidate_archive_sha256":digest(output),"installed_feature_ids":[f["id"] for f in features]}
        parent["selected_candidate_sha256"]=digest(output)
        write(mapping,parent)
        write(mapping.with_name("feature-map.json"),
              {"source_archive_sha256":digest(source),"candidate_archive_sha256":digest(output),
               "preserved_source_feature_count":len(old["features"]),
               "source_feature_roles":{"540":ANCHOR,"395":CARRIER},
               "added_features":{str(f["id"]):f for f in features},
               "modified_original_features":[],"configuration_table_exact":True,
               "installed_notes":"Head diameter gauge is consumed by intersect. Live body count is unchanged."})


def verify(source, model, receipt):
    rows={}
    names=[ANCHOR,CARRIER]
    for label, current in (("source",source),("candidate",model)):
        path=projection(current,f"inboard-anchor-{label}-reopen",names,keep_table=True)
        with Session(f"inboard-anchor-{label}",source=path) as sc:
            home=dump(sc,names)
            for mode in ("Operating","Service","Service with tilted pack"):
                sc.execute("config.activate",row=mode)
                inspected(sc)
                assert dump(sc,names)==home,(label,mode)
            sc.execute("config.activate",row="Operating")
            assert dump(sc,names)==home
            if label=="candidate":
                sc.execute("file.export",path=str(WORK/"inboard-anchor-completed.step"),bodies=[ANCHOR])
            rows[label]=home
    assert rows["candidate"][CARRIER]==rows["source"][CARRIER]
    assert 3.5 < rows["source"][ANCHOR]["volume_mm3"]-rows["candidate"][ANCHOR]["volume_mm3"] < 4.2
    write(receipt,{"candidate_sha256":digest(model),"source_sha256":digest(source),
                   "metrics":rows,"all_three_rows_and_neutral_return_exact":True})


if __name__=="__main__":
    command, *paths=sys.argv[1:]
    {"build":build,"verify":verify}[command](*(Path(p) for p in paths))
