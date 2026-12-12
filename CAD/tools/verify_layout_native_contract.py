"""Read-only ZIP/XML/BREP preservation checks for the exact new mass layouts.

This lightweight audit complements real FreeCAD collision/motion checks. It
proves retained interfaces by native bytes; changed BREP is reported, never
interpreted as a geometric equality or collision pass.
"""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
REMOVED={'GBallast','GTrimCoins','GTrimCassette','GTrimCover','GBalancePod','GBalanceCover'}
EXPECTED_CHANGE={'Battery','MainMotor','MainGear','GMainFork','GMainPinionFork','GBoard_steck','GArmLidR','GArmLidL','PendulumFrame'}


def read_native(path):
    with zipfile.ZipFile(path) as z:
        root=ET.fromstring(z.read('Document.xml'));nodes={o.get('name'):o for o in root.findall('./ObjectData/Object')}
        breps={}
        for name,node in nodes.items():
            prop=node.find("./Properties/Property[@name='Shape']/Part")
            if prop is not None and prop.get('file'):breps[name]=sha(z.read(prop.get('file')))
    return nodes,breps


def values(node):
    result={}
    for prop in node.findall('./Properties/Property'):
        normalized=copy.deepcopy(prop)
        # Hiding obsolete editor controls changes no dimension or expression.
        normalized.attrib.pop('status',None)
        result[prop.get('name')]=ET.tostring(normalized,encoding='unicode').strip()
    return result


def verify(version,candidate):
    old_nodes,old_breps=read_native(ROOT/f'Ball_v{version}.FCStd')
    nodes,breps=read_native(candidate)
    contract={}
    for n in ast.parse((ROOT/f'_v{version}_{"stable" if version == 8 else "layout"}.py').read_text()).body:
        if isinstance(n,ast.Assign):
            for t in n.targets:
                if isinstance(t,ast.Name) and t.id in ('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(n.value))
    physical=contract['PRINTED']|contract['HARDWARE']
    assert not REMOVED & nodes.keys(), 'Removed ballast objects remain in native'
    added=physical-old_breps.keys()
    allowed_added={'GWSRetainerClip'} if version==7 else set()
    assert added<=allowed_added and added<=contract['PRINTED'], 'Unexpected new physical bodies: '+str(added)
    changed=[n for n in sorted(physical-added) if breps[n]!=old_breps[n]]
    expected_change={'PendulumFrame','GWSKeeper','GMainFork'} if version==8 else EXPECTED_CHANGE | ({'BatteryCase','GArmPlateR','GXT60','GXT60Gate'} if version==7 else set())
    assert set(changed)<=expected_change, 'Unexpected retained body change: '+str(set(changed)-expected_change)
    assert breps['GCoins']==old_breps['GCoins'], 'Original moving coin geometry changed'
    assert all(breps[n]==old_breps[n] for n in ('ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL'))
    old_params,new_params=values(old_nodes['Params']),values(nodes['Params'])
    differences=[n for n in sorted(old_params.keys()|new_params.keys()) if old_params.get(n)!=new_params.get(n)]
    allowed={'battery_x','main_motor_front_x','steck_x','main_latch_x','main_winder_x',
             'main_winder_y0','main_winder_y1','main_winder_floor_radius','latch_slit','balance_x'}
    def expressions(node):
        return {e.get('path'):e.get('expression') for e in node.findall("./Properties/Property[@name='ExpressionEngine']/ExpressionEngine/Expression")}
    old_expr,new_expr=expressions(old_nodes['Params']),expressions(nodes['Params'])
    changed_expr={n:{'before':old_expr.get(n),'after':new_expr.get(n)} for n in old_expr.keys()|new_expr.keys() if old_expr.get(n)!=new_expr.get(n)}
    assert set(changed_expr)<=allowed, 'Unexpected dimensional expression changes: '+str(changed_expr)
    assert all(n in allowed or n=='ExpressionEngine' or n.startswith('trim_') for n in differences), 'Unexpected dimension changes: '+str(differences)
    assert 'balance_x' not in new_params and not any(n.startswith('trim_')for n in new_params), 'Obsolete ballast controls retained'
    for name in ('MainMotorShaft','WSMotorShaft','SideMotorRShaft','SideMotorLShaft'):
        prop=nodes[name].find("./Properties/Property[@name='Height']/Float")
        assert prop is not None and abs(float(prop.get('value'))-23.5)<1e-8, 'Changed stock shaft: '+name
    return {'version':version,'candidate_sha256':sha(candidate.read_bytes()),'baseline_sha256':sha((ROOT/f'Ball_v{version}.FCStd').read_bytes()),'physical_count':len(physical),'added_printed_bodies':sorted(added),'byte_identical_retained_breps':sorted(physical-set(changed)-added),'changed_retained_breps':changed,'changed_params':differences,'changed_parameter_expressions':changed_expr,'removed_ballast_objects_absent':True,'obsolete_trim_controls_absent':True,'V2_shells_bearings_and_moving_coin_geometry_byte_identical':True,'stock_shafts_mm':23.5,'scope':'ZIP/XML preservation; not a collision, connectivity, fit or support-removal pass.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',type=int,choices=(7, 8),required=True)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();result=verify(a.version,a.candidate)
    a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ('version','changed_retained_breps','changed_params')},indent=2))


if __name__=='__main__':main()
