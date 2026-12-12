"""Test the complete saved translation legs in both directions using exact screw sweeps."""
from pathlib import Path
import sys

from current import FRAME, MODEL, SHELLS, WORK, digest, read, write
from geometry_check import Part, V, bounds, box, common, compact_exact, frame, verify, volume
from screw_sections import cylinder

GUARD=.024
CHECKED={"BatteryMountScrew","CNCShield2MountScrew"}


def motion(before,after):
    return tuple(b-a for a,b in zip(before["center_of_mass"],after["center_of_mass"],strict=True))


def native_bounds(row):
    return tuple(tuple(row["bbox"][n]) for n in ("min","max"))


def from_step(ph,index,name,row):
    if name==FRAME:
        return verify(frame(),row,name)
    return verify(Part.read(str(WORK/f"service-{ph}"/str(index)/f"{name}.step")),row,name)


def separation(a,b):
    return max(max(x-v,u-y) for x,y,u,v in zip(*a,*b,strict=True))


def sweep_screw(screw,vector):
    cylinders=sorted((f.Surface.Radius,tuple(f.Surface.Center),bounds(f))
                     for f in screw.Faces if isinstance(f.Surface,Part.Cylinder))
    assert len(cylinders)==2
    axis=max(range(3),key=lambda i:abs(vector[i]))
    assert abs(vector[axis])>.01 and sum(abs(t) for i,t in enumerate(vector) if i!=axis)<1e-7
    swept=[]
    for r,(x,y,_),(lo,hi) in cylinders:
        z0,z1=lo[2],hi[2]
        assert all(abs(abs(f.Surface.Axis.z)-1.)<1e-7 for f in screw.Faces
                   if isinstance(f.Surface,Part.Cylinder))
        if axis==2:
            swept.append(cylinder(x,y,r,z0+min(0.,vector[2]),z1+max(0.,vector[2])))
        else:
            assert axis==0
            dx=vector[0]
            bridge=box((x+min(0.,dx),y-r,z0),(x+max(0.,dx),y+r,z1))
            swept.append(cylinder(x,y,r,z0,z1).fuse(bridge).fuse(cylinder(x+dx,y,r,z0,z1)).removeSplitter())
    solid=swept[0].fuse(swept[1]).removeSplitter()
    assert len(solid.Solids)==1 and solid.isValid() and solid.isClosed()
    return solid


def run(folder):
    rows=[]
    for ph in "BD":
        data=read(WORK/f"service-{ph}.json")
        assert data["restore_exact_to_stage_entry"]
        for index,step in enumerate(data["steps"]):
            if not step["exported_start_station"]:
                continue
            screw=next(n for n in step["movers"] if n in CHECKED)
            before,after=step["before"],step["after"]
            vector=motion(before[screw],after[screw])
            source=from_step(ph,index,screw,before[screw])
            swept=sweep_screw(source,vector)
            sb=bounds(swept)
            peers=[]
            for name in sorted(before.keys()-{screw}):
                if name == "NominalShellEnvelope":
                    continue
                v=motion(before[name],after[name])
                b0,b1=native_bounds(before[name]),native_bounds(after[name])
                bb=(tuple(min(x,y) for x,y in zip(b0[0],b1[0],strict=True)),
                    tuple(max(x,y) for x,y in zip(b0[1],b1[1],strict=True)))
                gap=separation(sb,bb)
                r={"peer":name}
                if gap>GUARD:
                    peers.append({**r,"kind":"guarded_swept_axis_separation","floor_mm":gap-GUARD})
                    continue
                if max(map(abs,v))>1e-7 or before[name]!=after[name]:
                    peers.append({**r,"kind":"open_peer_moved_in_leg","peer_translation_mm":v})
                    continue
                if name==SHELLS[1]:
                    peers.append({**r,"kind":"open_recovered_shell_pose_needed"})
                    continue
                try:
                    peer=from_step(ph,index,name,before[name])
                    evidence,c=compact_exact(swept,peer)
                    r["as_saved"]=evidence
                    if c is not None:
                        path=f"service-{ph}-{index}-{name.replace(' ','_')}-common.brep"
                        c.exportBrep(str(folder/path))
                        r["witness_geometry"]=path
                    if name==FRAME:
                        excision=Part.read(str(folder/f"{screw}-scratch-pilot-removed.brep"))
                        lo,hi=sb
                        crop=common(peer,box([a-.1 for a in lo],[a+.1 for a in hi]))
                        if crop.Solids:
                            changed=crop.cut(excision).removeSplitter()
                            assert changed.isValid()
                            r["scratch_pilot"]=compact_exact(swept,changed)[0]
                except (RuntimeError,AssertionError,Part.OCCError,FileNotFoundError) as e:
                    r["kind"]="open_exact_kernel"
                    r["reason"]=str(e)
                peers.append(r)
            rows.append({"phase":ph,"stage_station":index,"stage":step["label"],
                         "screw":screw,"translation_mm":vector,"same_swept_set_forward_and_return":True,
                         "native_exact_service_return":True,
                         "approach_method":"screw envelopes translated through saved legs, unmodeled thread rotation",
                         "swept_bounds_mm":sb,"peer_checks":peers})
            write(WORK/"service-exact.json",{"archive_sha256":digest(MODEL),"scope":"selected B and D screw and adjacent geometry only","legs":rows})
            print(ph,index,screw,len(peers),flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
