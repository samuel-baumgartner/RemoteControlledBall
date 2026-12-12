"""Read-only hardware packing probe for V7/V8 without added balance coins.

Heavy geometry checks run through remote-work cad. Existing frame/mounts and
main printed hub are intentionally excluded because they must be regenerated
for a new layout; their omission is explicit and never a release clearance.
"""
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0, str(ROOT/'tools'))
from parallel_collision import check_pairs

V = App.Vector
report = {'status':'read_only_feasibility', 'versions':{},
          'not_release_evidence':'Frame, battery mount and main hub/fork must be regenerated and separately checked.'}


def record():
    (OUT/'mass_relocation_probe.json').write_text(json.dumps(report, indent=2)+'\n')


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement()*obj.Placement.inverse()*shape.Placement
    return shape


def center(shape):
    return sum((s.CenterOfMass*s.Volume for s in shape.Solids), V())/sum(s.Volume for s in shape.Solids)


def bounds(shape):
    b=shape.BoundBox
    return [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]


for version in (7, 8):
    contract={}
    for node in ast.parse((ROOT/f'_v{version}_simple.py').read_text()).body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in ('PRINTED','HARDWARE'):
                    contract[target.id]=set(ast.literal_eval(node.value))
    path=ROOT/f'Ball_v{version}.FCStd'
    doc=App.openDocument(str(path))
    shapes={name:world(doc.getObject(name)) for name in contract['PRINTED']|contract['HARDWARE']}
    removed={'GBallast','GTrimCoins','GTrimCassette','GTrimCover','GBalancePod','GBalanceCover'}
    ignored=removed|{'PendulumFrame','MainMotor','MainGear','GMainFork','GMainPinionFork'}
    blockers={name:shape for name,shape in shapes.items() if name not in ignored}
    motor=shapes['MainMotor']; battery=shapes['Battery']
    c=center(motor)
    row={'model_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
         'motor_center_mm':list(c),'motor_bounds_mm':bounds(motor),
         'battery_center_mm':list(center(battery)),'battery_bounds_mm':bounds(battery),
         'main_motor_front_x_mm':float(doc.Params.main_motor_front_x),
         'motor_length_mm':float(doc.Params.motor_length),
         'stock_shaft_mm':float(doc.Params.motor_shaft_length),
         'main_tilt_deg':float(doc.Params.main_tilt),
         'motor_trials':[],'battery_trials':[]}
    report['versions'][str(version)]=row;record()
    # Include both requested +X moves and the physical body-centering move.
    deltas=sorted(set([10.,5.,0.,-5.,-8.,-c.x,-12.,-14.,-16.]))
    trials=dict(blockers); pairs=[]; labels=[]
    for dx in deltas:
        for tilt_delta in (0.,-3.,-5.,-8.,-10.):
            name='motor_'+str(len(labels));s=motor.copy()
            if tilt_delta:s.rotate(V(),V(1,0,0),tilt_delta)
            s.translate(V(dx,0,0));trials[name]=s
            labels.append((name,dx,tilt_delta))
            pairs.extend((name,n) for n in blockers)
    values=check_pairs(trials,pairs,workers=3)
    grouped={name:[] for name,_,_ in labels}
    for (name,other),value in zip(pairs,values):
        grouped[name].append({'part':other,'volume_mm3':value.volume})
    for name,dx,tilt in labels:
        s=trials[name]
        row['motor_trials'].append({'dx_mm':dx,'tilt_delta_deg':tilt,
            'center_mm':list(center(s)), 'bounds_mm':bounds(s),
            'hardware_and_existing_lid_clear':all(v['volume_mm3']<=.01 for v in grouped[name]),
            'hits':[v for v in grouped[name] if v['volume_mm3']>.01],
            'raw':grouped[name],
            'motor_only_moment_change_kg_mm':.280*dx})
    record()
    trials={name:s for name,s in shapes.items() if name not in removed|{'PendulumFrame','Battery'}}
    labels=[];pairs=[]
    for dx in (-25.,-20.,-17.5,-15.,-12.5,-10.,-7.5,-5.,0.,5.):
        name='battery_'+str(len(labels));s=battery.copy();s.translate(V(dx,0,0));trials[name]=s
        labels.append((name,dx));pairs.extend((name,n) for n in shapes if n not in removed|{'PendulumFrame','Battery'})
    values=check_pairs(trials,pairs,workers=3);grouped={n:[] for n,_ in labels}
    for (name,other),value in zip(pairs,values):grouped[name].append({'part':other,'volume_mm3':value.volume})
    for name,dx in labels:
        row['battery_trials'].append({'dx_mm':dx,'center_mm':list(center(trials[name])),
            'stock_clear':all(v['volume_mm3']<=.01 for v in grouped[name]),
            'hits':[v for v in grouped[name]if v['volume_mm3']>.01], 'raw':grouped[name],
            'battery_only_moment_change_kg_mm':.080*dx})
    record();App.closeDocument(doc.Name)
print('Read-only main-motor/battery packing probe complete.',flush=True)
