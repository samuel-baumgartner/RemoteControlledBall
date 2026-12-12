"""Test relocated belt sheets and a joined panel against the staged peers."""
from pathlib import Path
import sys

from hand import (BASE, BELT, CARRIER, FRAME, GUARD, JOURNALS, LeftShapes, Part, V,
                  bounds, box, capsule, check, doc, localize, moved, volume, witness)
from integrate import WORK, digest, read, write
from exact_mini import bound_gap


def exact_peers(transfer):
    for name,row in transfer["peers"].items():
        if name==FRAME:
            continue
        shape=Part.read(str(WORK/"stage-left"/f"{name}.step"))
        assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1,name
        assert abs(volume(shape)-row["volume_mm3"])<max(.01,volume(shape)*.0006),name
        yield name,shape


def translate_sign(axis, value):
    vec=[0.,0.,0.]
    vec[axis]=value
    return tuple(vec)


def run(source, dest):
    transfer=read(WORK/"stage-left.json")
    geo=LeftShapes(source)
    frame=geo[FRAME]
    framed=localize(frame,((-54.8,-9.,-9.),(-50.5,40.,75.)),pad=.1)
    assert framed.isValid()
    peers=dict(exact_peers(transfer))
    belt=peers[BELT]
    [feature]=[f for f in doc(source)["features"] if f["type"]=="move"
              and "HandLPart009" in f["bodies"] and f["angle"]=="HandLInput * 1"]
    u=V(0,*feature["origin"][1:]).normalize()
    center=sum(row[0] for row in bounds(belt))/2.
    report={"source_sha256":digest(source),"staged_native_inventory":transfer,
            "relocated_guarded_sheets":[]}
    for dx in (0.,-.8,.8,-1.20,1.20):
        x=center+dx
        rim=capsule(x,u,6.74)
        rim_length=belt.common(rim).Length
        assert abs(rim.Length-rim_length)<2e-5
        cutter=Part.Face(capsule(x-GUARD,u,6.74+GUARD)).extrude(V(2*GUARD,0,0))
        filled=framed.common(cutter)
        remaining=framed.cut(cutter)
        span=Part.Face(rim)
        uncovered=remaining.common(span)
        assert not uncovered.Vertexes
        hosted={}
        for name,shape in peers.items():
            if name==BELT:
                continue
            if bound_gap(bounds(cutter),bounds(shape))>.001:
                continue
            common=shape.common(cutter)
            if common.Vertexes:
                hosted[name]=witness(common)
        reactions={}
        for name in JOURNALS:
            for axis in range(3):
                for d in (-.03,.03):
                    k=f"{name}:{'XYZ'[axis]}:{d:+.2f}"
                    shape=moved(peers[name],translate_sign(axis,d))
                    common=filled.common(shape)
                    if volume(common)>2e-7:
                        reactions[k]=witness(common)
        report["relocated_guarded_sheets"].append({"X_mm":x,
            "belt_rim_length_mm":rim_length,"frame_occupancy":witness(filled),
            "frame_remainder_common_with_disk":witness(uncovered),
            "other_staged_occupants":hosted,"removed_journal_reaction_probes":reactions})
        print("HandL staged belt span",x,volume(filled),sorted(hosted),sorted(reactions),flush=True)
        write(dest/"HandL-staged-sheet-trials.json",report)

    # Keep all four guarded components, give them a 1.5 mm axial section
    # and join them through the disk with bridging members. This deliberately
    # tests the short direct joined panel before adding a key or altering a seat.
    cutter=Part.Face(capsule(center-.75,u,6.78)).extrude(V(1.5,0,0))
    pieces=sorted(framed.common(cutter).Solids,key=lambda s:s.CenterOfMass.z)
    assert len(pieces)==4
    centers=[s.CenterOfMass for s in pieces]
    bars=[]
    for a,b in zip(centers,centers[1:]):
        dv=b-a
        axis=dv.normalize()
        bars.append(Part.makeCylinder(1.2,(b-a).Length+1.0,a-.5*axis,axis))
    panel=pieces[0].fuse(pieces[1:]+bars).removeSplitter()
    assert panel.isValid() and len(panel.Solids)==1
    report["direct_joined_panel"]={"geometry":witness(panel),"as_seated_peer_checks":{},
                                  "axial_withdrawal_samples":{}}
    local=localize(frame,bounds(panel),pad=3.)
    remainder=local.cut(panel)
    for name,shape in peers.items():
        if bound_gap(bounds(panel),bounds(shape))>.001: 
            continue
        common=panel.common(shape)
        if volume(common)>2e-7:
            report["direct_joined_panel"]["as_seated_peer_checks"][name]=witness(common)
    for x in (-2.,2.):
        out=moved(panel,(x,0.,0.))
        common=out.common(remainder)
        report["direct_joined_panel"]["axial_withdrawal_samples"][str(x)]=witness(common)
        if x==2. and volume(common)>2e-7:
            common.exportBrep(str(dest/"HandLJoinedPanelPositiveXStop.brep"))
    panel.exportBrep(str(dest/"HandLDirectJoinedPanel.brep"))
    write(dest/"HandL-staged-sheet-trials.json",report)


if __name__=="__main__":
    run(*(Path(p) for p in sys.argv[1:]))
