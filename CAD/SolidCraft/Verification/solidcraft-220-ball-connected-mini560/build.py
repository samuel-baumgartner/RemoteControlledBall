"""Add native analytic jacket features and the external receiver to the one archive."""
from copy import deepcopy
from math import ceil, cos, sin
from pathlib import Path
import sys

from context import (BASE, FIXED, MODE, RECIPES, SOURCE, STOCK, TRAY, WIRE, archive,
                     digest, doc, move, read, staged_plan, write)

RECEIVER = "Mini560 slide-in receiver"
BENCH = "Mini560 external bench channel"
POSE_Y = "Mini560ConnectedTrayY"
POSE_Z = "Mini560ConnectedTrayZ"
RECEIVER_X = "Mini560ReceiverOffsetX"
LIFT_Z = "Mini560BenchLiftOffsetZ"
SEATED = "Service G/H checkpoint | receiver seated"
RELEASED = "Service G checkpoint | 00 prepared neutral"
NAMES = ("00 prepared neutral", "01 Z1.5", "02 Z3", "03 Z4.5", "04 Z6",
         "05 Z6 Y1.1", "06 Z6 Y2.2", "07 Z8 Y2.2", "08 Z10 Y2.2")
ROW_NAMES = tuple(f"Service G checkpoint | {x}" for x in NAMES)

def xyz_sum(a,b,scalar=1):
    return [x+y*scalar for x,y in zip(a,b,strict=True)]

def cross(a,b):
    i,j,k = a
    x,y,z = b
    return [j*z-k*y, k*x-i*z, i*y-j*x]

def mm(x):
    return f"{x:.17g} mm"

class Builder:
    def __init__(self, data):
        self.data = data
        self.next = data["next_id"]

    def ident(self):
        ident = self.next
        self.next += 1
        return ident

    def add(self, name, kind, **fields):
        ident = self.ident()
        row = dict(id=ident, name=name, type=kind, suppressed=True, **fields)
        self.data["features"].append(row)
        return ident

    @staticmethod
    def dimensions(ident, count):
        return [f"d{200000+ident*8+i}" for i in range(count)]

    def lane(self, name, recipe):
        wires = []
        joints = []
        last = 1
        for index, piece in enumerate(recipe,1):
            ident = f"w{index}"
            wire = {"id":ident,"space":"component"}
            if piece[0] == "line":
                _, a, b, _ = piece
                wire.update(pts=[a,b],fit=[a,b])
                end = 1
            else:
                _, c, r, t, a, radius = piece
                def point(angle):
                    return xyz_sum(c,[cos(angle)*x+sin(angle)*y
                                      for x,y in zip(r,t,strict=True)],radius)
                n = max(8,ceil(radius*a/.24))
                points = [point(a*j/n) for j in range(n+1)]
                wire.update(pts=points,fit=[points[0],point(a/2),points[-1]],
                            arc=dict(center=c,normal=cross(r,t),radius=radius,
                                     start=points[0],end=points[-1]))
                end = 2
            if index > 1:
                joints.append(dict(id=f"k{index-1}",type="coincident",
                                   a={"wire":f"w{index-1}","index":last},
                                   b={"wire":ident,"index":0}))
            wires.append(wire)
            last = end
        path = self.add(f"{name} | analytic R8 centerline","sketch",
                        plane={"name":"XY","type":"origin"},
                        sketch=dict(constraints=[],counters={"k":len(joints),"w":len(wires)},
                                    curves=[],points=[{"fixed":True,"id":"origin","pos":[0.,0.]}],
                                    view={"three_d":True},wire_constraints=joints,
                                    wires=wires,wires_joined=True))
        start = recipe[0][1]
        _, _, radial, tangent, _, _ = recipe[1]
        diameter, = self.dimensions(self.next,1)
        profile = self.add(f"{name} | jacket section","sketch",
            plane={"type":"custom","plane":{"origin":start,"x_dir":radial,
                   "y_dir":cross(radial,tangent)}},
            sketch={"constraints":[{"c":0,"id":"k1","param":diameter,"type":"diameter","value":3.2},
                                   {"id":"k2","p":0,"q":1,"type":"coincident"}],
                    "counters":{"c":1,"k":2},
                    "curves":[{"c":1,"construction":False,"id":"c1","r":1.6,"type":"circle"}],
                    "points":[{"fixed":True,"id":"origin","pos":[0.,0.]},
                              {"fixed":False,"id":"c1.center","pos":[0.,0.]}]})
        self.data["params"].append(dict(name=diameter,expr="ConverterJacketDiameter",unit="mm",model=True))
        self.data["visibility"]["hidden_sketches"].extend([path,profile])
        solid = self.add(name,"sweep",path=[wire["id"] for wire in wires],path_sketch=path,
                         body_names=[name],operation="new_body",profiles={"type":"all"},sketch=profile)
        return [path,profile,solid]

    def fixture(self, name, blocks):
        names = [name, *(f"{name} | construction {i}" for i in range(1,len(blocks)))]
        ids = []
        for n,(corner,high) in zip(names,blocks,strict=True):
            x,y,z = [str(b-a) for a,b in zip(corner,high,strict=True)]
            ids.append(self.add(n,"box",corner=list(corner),length=x,width=y,height=z,
                               body_names=[n],operation="new_body",
                               param_names=self.dimensions(self.next,3)))
        # STEP-free assembly keeps the receiver and channel editable.
        ids.append(self.add(f"{name} | join","combine", target=name,tools=names[1:],
                            operation="join",keep_tools=False))
        return ids

def fixture(builder):
    stock = read(STOCK/"receipts/Mini560-short-park.json")["receiver"]
    z = stock["reactions"][0]["seat_z_mm"]
    assert [r["xy_mm"] for r in stock["reactions"]] == [[-12.,57.],[12.,57.]]
    assert stock["stop_y_mm"] == 78.
    base = z-1.55
    receiver = builder.fixture(RECEIVER, [
        ((-14,55,base),(14,59,z-.25)),
        ((-14,55,z-1.2),(-10,59,z)), ((10,55,z-1.2),(14,59,z)),
        ((11,55,base),(19.8,80,z-.25)), ((18.3,76,z-.5),(19.8,80,z+3)),
        ((19.25,76.5,base),(22,79.5,base+1.3)), ((21.8,76.5,base-3),(86,79.5,base+1.3)),
    ])
    bench = builder.fixture(BENCH, [
        ((73,74.8,base-6),(120,81.2,base-3)),
        ((73,74.8,base-3.2),(120,76.4,base+1.5)),
        ((73,79.6,base-3.2),(120,81.2,base+1.5)),
    ])
    for name, xyz in ((RECEIVER,[RECEIVER_X,"0",LIFT_Z]),(BENCH,["0","0",LIFT_Z])):
        ident = builder.ident()
        row = move(ident,f"{name} | approach datum",[name],xyz)
        row.update(suppressed=True,param_names=builder.dimensions(ident,4))
        builder.data["features"].append(row)
        receiver.append(ident)
    return receiver+bench

def build(target, source_map):
    data = doc(SOURCE)
    original = deepcopy(data)
    builder = Builder(data)
    knots = read(RECIPES)
    assert len(knots) == len(ROW_NAMES)
    for key, expr, comment, favorite in (
        (POSE_Y,"0 mm","Use saved Stage G rows. Manual tray edits invalidate the wire proof.",False),
        (POSE_Z,"0 mm","Use saved Stage G rows. Manual tray edits invalidate the wire proof.",False),
        (RECEIVER_X,"34 mm","At G08 slide from +34 mm to 0 mm while the bench lift is at −0.12 mm.",True),
        (LIFT_Z,"-0.12 mm","After completing the receiver slide raise this datum from −0.12 mm to 0 mm.",True),
    ):
        data["params"].append(dict(name=key,expr=expr,unit="mm",model=False,comment=comment))
        if favorite:
            data["favorites"].append(key)

    # Preserve the original separated moves and default expressions. Add a
    # separately controlled translation for the same physical tray packet.
    ident = builder.ident()
    connected_move = move(ident,"G | place the tray at the connected checkpoint",TRAY,["0",POSE_Y,POSE_Z])
    connected_move.update(suppressed=True,param_names=builder.dimensions(ident,4))
    data["features"].append(connected_move)
    stock_flex = set(WIRE)-set(FIXED)
    stock_ids = {f["id"] for f in original["features"] if f["name"] in stock_flex
                 or (f["name"].startswith("Mini560 B stow reserve ") and f.get("body_names"))
                 or f["name"] == "Mini560 B | join continuous R8 stow reserve"}
    assert len(stock_ids) == 32
    by_id = {f["id"]: f for f in original["features"]}
    stock_ids |= {by_id[i]["sketch"] for i in stock_ids if "sketch" in by_id[i]}

    sections = [[] for _ in knots]
    flex_ids = [[] for _ in knots]
    for index, knot in enumerate(knots[1:],1):
        for side in "AB":
            recipe = knot["lanes"][side]["recipe"]
            name = f"G{index:02} | Mini560 {side} flex"
            flex_ids[index].extend(builder.lane(name,recipe))
            sections[index].append(name)
    fixture_ids = fixture(builder)
    data["metadata"].setdefault("com.rcball.integration",{})["connected_mini560"] = (
        "G00–G08 show discrete analytic checkpoints at the saved datum. "
        "Select checkpoint rows in order. Use the analytic replay for the intervening wire shapes. "
        "Manual edits are outside the checkpoint proof. Receiver slide then vertical seat precedes "
        "the indexed H controls.")
    data["metadata"]["com.rcball.integration"]["connected_mini560_stage_rows_are_checkpoints"] = True

    table = data["configs"]
    original_count = len(table["columns"])
    home = next(row for row in table["rows"] if row["name"] == MODE)
    entry, steps, _ = staged_plan()["G"]
    stage = entry | {k:v for step in steps[:5] for k,v in step["controls"].items()}
    stage["Mini560ServiceSeparated"] = "0"
    params = list(dict.fromkeys((*stage,POSE_Y,POSE_Z,RECEIVER_X,LIFT_Z)))
    default = {r["name"]:r["expr"] for r in data["params"]}
    existing = {c.get("param") for c in table["columns"]}
    params = [p for p in params if p not in existing]
    table["columns"].extend({"param":p} for p in params)
    optional = [connected_move["id"], *sorted(stock_ids),
                *(i for group in flex_ids for i in group), *fixture_ids]
    assert len(set(optional)) == len(optional)
    table["columns"].extend({"suppress":i} for i in optional)
    for row in table["rows"]:
        row["cells"].extend(default[p] for p in params)
        row["cells"].extend("false" if i in stock_ids else "true" for i in optional)
    for display, i in [*(zip(ROW_NAMES,range(len(knots)),strict=True)), (SEATED,len(knots)-1)]:
        _, y, z = knots[i]["translation_mm"]
        values = stage | {POSE_Y:mm(y),POSE_Z:mm(z)}
        if display == SEATED:
            values |= {RECEIVER_X:"0 mm", LIFT_Z:"0 mm"}
        active = set(flex_ids[i] or stock_ids)
        active.add(connected_move["id"])
        if i == len(knots)-1:
            active.update(fixture_ids)
        cells = [*home["cells"][:original_count], *(values.get(p,default[p]) for p in params),
                 *("false" if i in active else "true" for i in optional)]
        table["rows"].append(dict(id=builder.ident(),name=display,cells=cells))
    data["next_id"] = builder.next
    archive(target,data,[SOURCE])
    assert data["features"][:len(original["features"])] == original["features"]
    assert data["components"] == original["components"] and data["occurrences"] == original["occurrences"]
    assert data["params"][:len(original["params"])] == original["params"]
    assert table["columns"][:original_count] == original["configs"]["columns"]
    for saved, prior in zip(table["rows"][:len(original["configs"]["rows"])],
                            original["configs"]["rows"],strict=True):
        assert {**saved,"cells":saved["cells"][:original_count]} == prior
    write(source_map,{"source_sha256":digest(SOURCE),"archive_sha256":digest(target),
          "original_rows":[r["name"] for r in original["configs"]["rows"]],
          "checkpoint_rows":dict(zip(ROW_NAMES, (k["translation_mm"] for k in knots),strict=True)),
          "seated_row":SEATED,"feature_ids_added":[f["id"] for f in data["features"][len(original["features"]):]],
          "original_features_changed":[],"stock_flex_controlled_feature_ids":sorted(stock_ids),
          "source_parameters_occurrences_and_configuration_cells_preserved":True,
          "checkpoints_live_flex_bodies":dict(zip(ROW_NAMES,sections,strict=True)),
          "external_fixture_bodies":[RECEIVER,BENCH],"mount_preparation":stage})
    print(f"Paired editable native checkpoints assembled in {target}", flush=True)

if __name__ == "__main__":
    build(*(Path(p) for p in sys.argv[1:]))
