"""Transfer the archived staged peer poses needed for the local exact checks."""
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent.parent/"solidcraft-220-ball-service-closure"
sys.path.insert(0,str(BASE))
from native_geometry import Session, dump, geometric_gap, inspected, metrics, mount_settings, projection, settings
from integrate import WORK, digest, read, write

SPAN = {"bbox": {"min": [-54.,-7.,-7.], "max": [-51.3,35.,73.]}}


def measured_pose(row, expected):
    arrays=[(row["bbox"][k],expected["bbox"][k]) for k in ("min","max")]
    if "center_of_mass" in expected:
        arrays.append((row["center_of_mass"],expected["center_of_mass"]))
    delta=max(abs(a-b) for x,y in arrays for a,b in zip(x,y,strict=True))
    return (delta, abs(row["volume_mm3"]-expected.get("volume_mm3",row["volume_mm3"])))


def hand(model):
    staged=read(BASE/"receipts/source-stage-entry-inventory.json")["staged"]
    names={n for n,r in staged.items() if geometric_gap(r,SPAN)<.01 and n!="NominalShellEnvelope"}
    names.update(("HandLPart018","HandLPart019","HandLPart010","HandLPart031"))
    scope=projection(model,"staged-left-peer-scope",names,mode="Service with tilted pack")
    folder=WORK/"stage-left"
    folder.mkdir(exist_ok=True)
    with Session("archived-left-post-F",source=scope) as sc:
        inspected(sc)
        settings(sc,mount_settings())
        settings(sc,{"HandLAnchorRelease":"1"})
        placed=dump(sc,sorted(names))
        for n, row in placed.items():
            if n in ("HandLAnchorScrew001","InstalledPiece221","InstalledPiece215"):
                continue
            delta,dv=measured_pose(row,staged[n])
            assert delta<.004 and dv<.02,(n,delta,dv)
        for n in sorted(names-{"ConnectedTrialFrame"}):
            sc.execute("file.export",path=str(folder/f"{n}.step"),bodies=[n])
    write(WORK/"stage-left.json",{"source_sha256":digest(model),"box":SPAN,
                                  "body_inventory_count":len(staged),"peers":placed})


def padding(model):
    state=read(WORK/"inventory.json")["staged"]
    # Every fixed upstream cylinder and bend whose jacket is retained during
    # the search gets the same padding as the variable part.
    names={n for n in state if n.startswith(("Converter A section ","Converter B section "))
           and int(n.split()[-1])<=4}
    scope=projection(model,"staged-converter-prefix",names,mode="Service with tilted pack")
    p=WORK/"stage-g"
    with Session("archived-staged-converter-prefix",source=scope) as sc:
        inspected(sc)
        settings(sc,mount_settings())
        for n,row in metrics(sc,sorted(names)).items():
            delta,dv=measured_pose(row,state[n])
            assert delta<.004 and dv<.02,(n,delta,dv)
        settings(sc,{"ConverterJacketDiameter":"3.7 mm"})
        revised=metrics(sc,sorted(names))
        for name in sorted(names):
            sc.execute("file.export",path=str(p/f"{name}.step"),bodies=[name])
    transfers=read(WORK/"transfer.json")
    transfers["names"]=sorted(names|set(transfers["names"]))
    bind=read(WORK/"transfer-bound.json")
    bind["entry"].update(revised)
    updated=read(WORK/"inventory.json")
    updated["staged"].update(revised)
    write(WORK/"transfer.json",transfers)
    write(WORK/"transfer-bound.json",bind)
    write(WORK/"inventory.json",updated)


if __name__=="__main__":
    mode, source=sys.argv[1:]
    {"hand":hand,"padding":padding}[mode](Path(source))
