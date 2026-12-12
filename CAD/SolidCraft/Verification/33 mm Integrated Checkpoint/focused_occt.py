"""Exact local solid controls from embedded integration operands on pop-os."""
import sys

from integrate import OUT, WORK, digest, doc, read, write

here = OUT.parent / "reports/v9-resume/deps/squashfs-root/usr"
sys.path.insert(0,str(here / "lib"))
import FreeCAD as App
import Part
from zipfile import ZipFile

V = App.Vector
ZERO = V(0,0,0)


class Operands:
    def __init__(self, model):
        self.path = model
        self.rows = {name:f for f in doc(model)["features"] if f["type"]=="import"
                     for name in f["body_names"]}

    def __getitem__(self,name):
        f = self.rows[name]
        p = WORK / (name + ".step")
        with ZipFile(self.path) as z:
            p.write_bytes(z.read(f["step_blob"]))
        return Part.read(str(p))


def moved(shape,delta,angle=0):
    copy = shape.copy()
    if angle:
        copy.rotate(ZERO,V(0,1,0),angle)
    copy.translate(V(*delta))
    return copy


def volume(solid):
    return sum(s.Volume for s in solid.Solids)


def bounds(body):
    b=body.BoundBox
    return ((b.XMin,b.YMin,b.ZMin),(b.XMax,b.YMax,b.ZMax))


def pair(a,b,clip=False):
    ba,bb = bounds(a),bounds(b)
    gap = max(max(x-v,u-y) for x,y,u,v in zip(*ba,*bb))
    if gap > .001:
        return {"status":"separated by conservative axis bounds","floor_mm":gap}
    if clip:
        origin = V(*(v-.02 for v in ba[0]))
        extent = [y-x+.04 for x,y in zip(*ba)]
        b = b.common(Part.makeBox(*extent,origin))
    if b.isNull():
        return {"status":"empty exact local section","overlap_mm3":0.}
    common = a.common(b)
    return {"status":"exact local common and distance", "overlap_mm3":volume(common),
            "distance_mm":a.distToShape(b)[0],"valid_common":common.isValid() or common.isNull()}


SWITCHES = (("SwitchPlunger","InstalledPiece221","InstalledPiece222",-1),
            ("SwitchPlunger001","InstalledPiece215","InstalledPiece223",1))


def switches(geometry, report):
    cradle = geometry["InstalledPiece327"]
    rows = []
    for p,h,k,sign in SWITCHES:
        plunger,housing,keeper = [geometry[n] for n in (p,h,k)]
        for angle in [88.,88.5,89.,89.125,89.25,89.296875,89.3125,89.375,89.5,89.625,89.75,89.875,89.9375,90.]:
            target = moved(cradle, (0,0,0), sign*angle)
            # Test the scratch endpoints and the minimum true axial translation
            # that removes the exact overlap in this slice.
            nominal = pair(plunger,target)
            scratch = min(.39,max(0,(angle-89.296875)*(.37/.703125)+.02))
            trials = [(0.,nominal)]
            lo,hi = 0.,.39
            if nominal.get("overlap_mm3",0)>2e-8:
                for j in range(15):
                    mid = (lo+hi)/2
                    trial = pair(moved(plunger,(0,0,mid)),target)
                    if trial.get("overlap_mm3",0)>2e-8:
                        lo = mid
                    else:
                        hi = mid
                trials += [(lo,pair(moved(plunger,(0,0,lo)),target)),
                           (hi,pair(moved(plunger,(0,0,hi)),target))]
            shifted = moved(plunger,(0,0,scratch))
            row = {"WS_deg":sign*angle,"plunger":p,"scratch_Z_mm":scratch,
                   "scratch":pair(shifted,target),"native_roots":trials,
                   "travel_band_mm":[lo,hi] if len(trials)>1 else [0.,0.],
                   "cradle_to_housing":pair(housing,target),
                   "cradle_to_keeper":pair(keeper,target)}
            rows.append(row)
            write(report,{"archive_sha256":digest(geometry.path),"scope":"OCCT exact stations in installed datum","stations":rows})
            print(p,angle,row["travel_band_mm"],row["scratch"],flush=True)


def left(geometry, report):
    name = "ConnectedTrialFrame"
    frame_source = OUT / "solidcraft-220-v5-wired-ws-integrated/frame-753-wired-ws.brep"
    cutter = OUT / "solidcraft-220-close-hand-operation/HandLPhaseRelief.step"
    stock = Part.read(str(frame_source))
    tool = Part.read(str(cutter))
    frame = stock.cut(tool).removeSplitter()
    assert frame.isValid() and len(frame.Solids) == 1
    assert abs(stock.Volume - frame.Volume - 1.9017) < .002
    belt = geometry["HandLPart010"]
    journal = geometry["HandLPart019"]
    carrier = geometry["HandLPart031"]
    upper = geometry["HandLPart018"]
    anchor = Part.read(str(OUT / "motor-62-220mm-hand-belt-openable-eye/HandLAnchorScrew001-shorter-head.brep"))
    peers = {name:frame,"HandLPart010":belt,"HandLPart018":upper}
    results = []
    for part, solid, movements, tested in (
        ("HandLPart019",journal,[(0,-2,0),(-.1,0,0),(.1,0,0),(-.5,-.25,0),(.5,-.25,0),
                               (-2,-.25,0),(2,-.25,0),(0,-.25,.25),(0,-.25,-.25)],
                               peers),
        ("HandLPart018",upper,[(0,.25,0),(0,1,0),(-.25,0,0),(.25,0,0),(-.5,.25,0),(.5,.25,0)],
                               {name:frame,"HandLPart010":belt,"HandLPart019":journal}),
        ("HandLPart031",carrier,[(0,1,0),(-.25,0,0),(.25,0,0),(0,0,.25),(0,0,-.25)],
                               {name:frame,"HandLPart010":belt}),
        ("HandLAnchorScrew001",anchor,[(0,.1,0),(0,.5,0),(0,1,0),(-.15,.5,0),(.15,.5,0)],
                               {name:frame,"HandLPart010":belt,"HandLPart031":carrier}),
        ("HandLPart010",belt,[(-.08,0,0),(.08,0,0),(0,.1,0),(0,-.1,0)],
                               {name:frame,"HandLPart019":journal,"HandLPart018":upper,
                                "HandLAnchorScrew001":anchor}),
    ):
        for vector in movements:
            m = moved(solid,vector)
            collisions={key:pair(m, imposed, clip=key==name) for key,imposed in tested.items()}
            row={"body":part,"offset_mm":vector,"peers":collisions}
            results.append(row)
            write(report,{"archive_sha256":digest(geometry.path),
                 "scope":"Exact local section of the sealed BREP and matching removal tool, already bound by the sealed native frame roundtrip.",
                 "left_frame_authority":digest(frame_source),"left_frame_cutter":digest(cutter),
                 "omitted_prerequisites":"Shafts, external caps and relevant tools assumed already supported and withdrawn. No omitted geometry earns pass.",
                 "attempts":results})
            print(part,vector,{n:r.get("overlap_mm3",r.get("floor_mm")) for n,r in collisions.items()},flush=True)


def anchor_escort(geometry, report):
    asset=OUT / "motor-62-220mm-hand-belt-openable-eye/HandLAnchorScrew001-shorter-head.brep"
    anchor = Part.read(str(asset))
    belt = geometry["HandLPart010"]
    samples = []
    for xyz in ((0,0,0),(0,.1,0),(0,.2,0),(0,.3,0),(0,.5,0),
                (0,1,0),(-.15,.5,0),(.15,.5,0),(0,.5,.15),(0,.5,-.15)):
        screw = moved(anchor,xyz)
        samples.append({"screw_translation_mm":xyz,"screw_vs_indexed_belt":pair(screw,belt,clip=True)})
    write(report,{"archive_sha256":digest(geometry.path),"installed_short_head_brep_sha256":digest(asset),
        "scope":"Exact BREP bound to landed head trim by sealed native roundtrip; lateral screw moves are dof probes, not permitted before the stock threads disengage.",
        "stations":samples})


if __name__ == "__main__":
    mode, model, dest = sys.argv[1:]
    {"switches":switches,"left":left,"anchor":anchor_escort}[mode](Operands(model),dest)
