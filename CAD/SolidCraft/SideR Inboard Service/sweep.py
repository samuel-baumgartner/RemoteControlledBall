"""Conservative Cartesian and boundary-sweep proof for rigid linear legs."""
import hashlib
import json
import os
from math import hypot
from pathlib import Path
import sys
import zipfile

from explore import (WORK, RIGHT, LEFT, LID, STATOR, ROTOR, PINION, GEAR, CAP, BEARING,
                     KEEPER, FASTENERS, V, Part, read, bounds, common, transformed)
from web import box
from support import cradle, fork, mandrel, PINION_OUT

EPS = .000002
NAME_CRADLE = "External SideR cradle"
NAME_FORK = "External pinion fork"
NAME_MANDREL = "Repositioned stock D mandrel"
PARKED = {
    CAP:(24,-140,-120),GEAR:(14,0,-120),PINION:(PINION_OUT,-50,0),
    KEEPER:(0,65,-48),FASTENERS[0]:(0,135,-53),FASTENERS[1]:(0,135,-53),
    "InstalledPiece012":(165,0,0), "InstalledPiece160":(170,0,0),
    "InstalledPiece001":(10.2,140,-120), BEARING:(10.2,140,-120),
    "CapRServiceScrewLower":(12,0,-120),"CapRServiceScrewUpper":(12,0,-120),
}
PITCH_ORBITS = {"PitchRPart010":(-40.87,0.0,28.81515), "PitchRPart011":(-40.87,0.0,28.47502)}
INACTIVE = {
    "FixturePlatform":"v96 bay transfer starts after SideR service",
    "FixtureHandle":"v96 transfer handle is attached after the bridge leaves",
    "FixtureMandrel":"v96 inboard drawing fixture is off the assembly. The stock D mandrel is redeployed from +X.",
}


def space(b):
    return tuple(b[::2]),tuple(b[1::2])


def shift_bounds(b,delta):
    return tuple(tuple(a+d for a,d in zip(point,delta,strict=True)) for point in b)


def cover_bounds(b,delta):
    return (tuple(a+min(0,d) for a,d in zip(b[0],delta,strict=True)),
            tuple(a+max(0,d) for a,d in zip(b[1],delta,strict=True)))


def axis_gap(a,b):
    return max(max(a[0][i]-b[1][i],b[0][i]-a[1][i]) for i in range(3))


def volume_fidelity(s, native):
    relative_volume = abs(s.Volume-native["volume_mm3"])
    box_bounds = bounds(s)
    n = native["bbox"]
    residual = {"volume_mm3":relative_volume,
                "bounds_mm":max(abs(a-b) for i,k in enumerate(("min","max"))
                                for a,b in zip(n[k],box_bounds[i::2],strict=True)),
                "centroid_mm":max(abs(a-b) for a,b in zip(native["center_of_mass"],s.Solids[0].CenterOfMass,strict=True))}
    assert residual["volume_mm3"]<.025 and residual["bounds_mm"]<.015 and residual["centroid_mm"]<.012, residual
    assert len(s.Solids)==1 and s.isValid()
    return residual


class Scene:
    def __init__(self, station):
        self.station=station
        selection=json.loads((WORK/f"{station}-peer-selection.json").read_text())
        self.reference={}
        archive=Path(__file__).resolve().parent/"Ø220-Combined-V5-SideR-REVIEW.sc"
        archive=Path(os.environ.get("SIDE_V5_NATIVE_MODEL",str(archive)))
        self.archive=archive
        self.archive_hash=hashlib.sha256(archive.read_bytes()).hexdigest()
        allowed={self.archive_hash}
        binding_path=WORK/"annotation-binding.json"
        if binding_path.is_file():
            binding=json.loads(binding_path.read_text())
            if binding["final"]==self.archive_hash and not binding["geometry_or_control_expression_edits"]:
                allowed.add(binding["before"])
        self.operand_export_archives=set()
        for path in sorted((WORK/station).glob("export-*.json")):
            receipt=json.loads(path.read_text())
            if receipt["source"] in allowed:
                self.operand_export_archives.add(receipt["source"])
                self.reference.update(receipt["bodies"])
        assert self.reference.keys() == selection["selected"].keys(), selection["selected"].keys()-self.reference.keys()
        self.geom={}
        self.fidelity={}

    def placed(self,name,delta=(0,0,0)):
        if name not in self.geom:
            path=WORK/self.station/(name+".step")
            assert hashlib.sha256(path.read_bytes()).hexdigest()==self.reference[name]["sha256"],name
            s=read(self.station,name)
            native=self.reference[name]["metrics"]
            if name == "HandRCaptiveHub":
                # The historical native STEP writer exchanges a bad solid for
                # this body. Its embedded source is already in neutral world
                # placement, and none of the D settings move the hub.
                with zipfile.ZipFile(self.archive) as z:
                    doc=json.loads(z.read("document.json"))
                    feature,= (f for f in doc["features"] if name in f.get("body_names",[]))
                    blob=feature["step_blob"]
                    data=z.read(blob)
                assert hashlib.sha256(data).hexdigest()==Path(blob).stem
                raw_path=WORK/"HandRCaptiveHub-neutral-embedded.step"
                raw_path.write_bytes(data)
                residual=abs(s.Volume-native["volume_mm3"])
                s=Part.read(str(raw_path))
                self.fidelity[name]=volume_fidelity(s,native) | {
                    "original_export_volume_residual_mm3":residual,"bound_embedded_source":blob}
            else:
                self.fidelity[name]=volume_fidelity(s,native)
            self.geom[name]=s
        return transformed(self.geom[name],delta) if any(delta) else self.geom[name]

    def bbox(self,name,delta=(0,0,0)):
        raw=self.reference[name]["metrics"]["bbox"]
        return shift_bounds((raw["min"],raw["max"]),delta)


def evaluate_pair(body, motion, peer, extent, peer_bounds):
    envelope = box(*extent)
    clipped = envelope.common(peer)
    stock_total = clipped.Volume
    if stock_total<=EPS:
        return {"status":"clear","method":"Cartesian cover","cover_common_mm3":stock_total}
    for fraction in (0,.01,.025,.05,.1,.2,.35,.5,.65,.8,.95,1):
        position=tuple(fraction*v for v in motion)
        contact = common(transformed(body,position),clipped)
        if contact>EPS:
            return {"status":"blocked","fraction":fraction,"translation_mm":position,
                    "exact_common_mm3":contact,"cover_common_mm3":stock_total}
    direction=V(*motion)
    unit=V(*motion)
    unit.normalize()
    unresolved=[]
    for i,face in enumerate(body.Faces):
        surface=face.Surface
        if isinstance(surface,Part.Plane) and abs(surface.Axis.dot(unit)) < 1e-10:
            continue
        if isinstance(surface,Part.Cylinder) and abs(surface.Axis.dot(unit)) > 1-1e-10:
            continue
        skin=cover_bounds(space(bounds(face)),motion)
        if axis_gap(skin,peer_bounds)>1e-7:
            continue
        prism=face.extrude(direction)
        if not prism.Solids or not prism.isValid():
            widths=[b-a for a,b in zip(*skin,strict=True)]
            if any(w<1e-8 for w in widths):
                continue
            prism=box(*skin)
        collision=common(prism,clipped)
        if collision>EPS:
            unresolved.append({"face":i,"cover_common_mm3":collision})
    return {"status":"unresolved" if unresolved else "clear","method":"start solid and boundary sweep",
            "cover_common_mm3":stock_total,"unresolved_boundary_faces":unresolved}


def leg(scene, name, body, motion, excluded, parked):
    extent=cover_bounds(space(bounds(body)),motion)
    results={}
    for other in sorted(scene.reference.keys() - excluded - INACTIVE.keys()):
        peer_delta=parked.get(other,(0,0,0))
        bound=scene.bbox(other,peer_delta)
        separation=axis_gap(extent,bound)
        if separation>.00001:
            results[other]={"status":"clear","method":"native world AABB separation",
                            "gap_mm":separation}
            continue
        if name == ROTOR and other in PITCH_ORBITS:
            y,z,radius = PITCH_ORBITS[other]
            # Only axis translation. Use the rotor centerline throughout the leg.
            a,b=extent
            ymin,ymax = a[1]+2.5,b[1]-2.5
            zmin,zmax = a[2]+2.5,b[2]-2.5
            lower=hypot(max(0,ymin-y,y-ymax),max(0,zmin-z,z-zmax))-radius-2.5
            if lower > .0001:
                results[other]={"status":"clear","method":"certified Pitch tooth and rotor cylinders",
                                "gap_mm":lower}
                continue
        print(name,"against",other,flush=True)
        peer=scene.placed(other,peer_delta)
        results[other]=evaluate_pair(body,motion,peer,extent,bound)
    return {"body":name,"delta":motion,"extent_mm":extent,"bound_results":results,
            "guaranteed_complete":all(v["status"]=="clear" for v in results.values())}


def motor():
    scene=Scene("motor")
    legs = [
        ("retract",(0,0,0),(-4,0,0)),
        ("initial lower",(-4,0,0),(0,0,-55)),
        ("pack bypass",(-4,0,-55),(0,-24,0)),
        ("terminal lower",(-4,-24,-55),(0,0,-65)),
        ("straight-drop pack failure control",(-4,0,-55),(0,0,-65)),
    ]
    exclude={STATOR,ROTOR}
    result={"source_archive":scene.archive_hash,"operand_export_archives":sorted(scene.operand_export_archives),
            "stage_assumptions":PARKED,"inactive_tools":INACTIVE,"members":[],
            "proof_direction":"Each accepted linear leg covers exactly the same configurations in both directions."}
    output=WORK/"motor-sweep.json"
    for stage,start,delta in legs:
        group=[(STATOR,scene.placed(STATOR,start)),(ROTOR,scene.placed(ROTOR,start)),
               (NAME_CRADLE,transformed(cradle(),start))]
        if stage=="straight-drop pack failure control":
            group=group[:1]
        print(stage,flush=True)
        for name,body in group:
            row=leg(scene,name,body,delta,exclude,PARKED)
            result["members"].append({"stage":stage,**row})
            result["native_STEP_fidelity"]=scene.fidelity
            output.write_text(json.dumps(result,indent=2)+"\n")
            print(stage,name,row["guaranteed_complete"],flush=True)


if __name__=="__main__":
    motor()
