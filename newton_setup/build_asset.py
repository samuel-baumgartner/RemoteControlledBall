import json,math
from pathlib import Path
import numpy as np
import xml.etree.ElementTree as E
O=Path('outputs/newton-bootstrap');m=json.loads((O/'manifest.json').read_text());L=m['links'];vec=lambda a:' '.join('%.10g'%v for v in a)
r=E.Element('mujoco',model='RemoteControlledBall_spatial_v1');E.SubElement(r,'compiler',angle='radian',meshdir='.',autolimits='true');E.SubElement(r,'option',timestep='.002',gravity='0 0 -9.81',integrator='implicitfast',iterations='50')
d=E.SubElement(r,'default');E.SubElement(d,'joint',damping='.015',armature='.00001');E.SubElement(d,'geom',friction='.7 .005 .0001',condim='3')
a=E.SubElement(r,'asset');w=E.SubElement(r,'worldbody');E.SubElement(w,'geom',name='floor',type='plane',size='3 3 .1',rgba='.7 .7 .7 1')
E.SubElement(w,'light',pos='0 -1 2',dir='0 0 -1',diffuse='.9 .9 .9',ambient='.4 .4 .4')
bodies={};acts=E.SubElement(r,'actuator')
for n,l in L.items():
 o=np.array(l['origin'])/1000;parent=l['parent'];rel=o-(np.array(L[parent]['origin'])/1000 if parent else 0)
 if not parent:rel+=np.array([0,0,.20])
 b=E.SubElement(bodies[parent] if parent else w,'body',name=n,pos=vec(rel));bodies[n]=b
 if not parent:E.SubElement(b,'freejoint',name='floating')
 else:
  j=dict(name=n,type='hinge',axis=vec(l['axis']))
  if l['limits'] is not None:j['range']=vec(np.radians(l['limits']))
  E.SubElement(b,'joint',**j);E.SubElement(acts,'motor',name=n,joint=n,ctrllimited='true',ctrlrange='-.3 .3',forcelimited='true',forcerange='-.3 .3')
 I=np.array(l['inertia_com_kg_m2']);E.SubElement(b,'inertial',pos=vec(l['com_link_m']),mass=str(l['mass_kg']),fullinertia=vec([I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]]))
 for p in [p for p in m['parts'] if p['link']==n]:
  E.SubElement(a,'mesh',name=p['name'],file=p['mesh']);rgba='.4 .65 .85 .20' if n=='shell' else '.85 .45 .15 1' if 'arm' in n or 'elbow' in n else '.35 .4 .45 1'
  E.SubElement(b,'geom',name=p['name'],type='mesh',mesh=p['name'],contype='0',conaffinity='0',group='2',density='0',rgba=rgba)
 if n=='shell':E.SubElement(b,'geom',name='shell_contact',type='sphere',size='.0975',rgba='.2 .6 .9 .12',group='3',density='0')
 if n.startswith(('elbow','forearm')):
  s=n[-1];k=json.loads((O/'input/kinematics.json').read_text());start=np.array(k['Joint1Pivot'+s] if n.startswith('elbow') else k['Joint2Pivot'+s])/1000-o;end=np.array(k['Joint2Pivot'+s] if n.startswith('elbow') else k['TipPoint'+s])/1000-o
  E.SubElement(b,'geom',name=n+'_contact',type='capsule',fromto=vec(np.r_[start,end]),size='.004',density='0',rgba='.6 .3 .1 .3',group='3')
  if n.startswith('forearm'):E.SubElement(b,'site',name='tip'+s,pos=vec(end),size='.002')
# Exclude all internal robot contacts: ground-only contact masks; no hull around internals.
for g in r.findall('.//geom'):
 if g.get('contype')!='0':g.set('contype','1' if g.get('name')=='floor' else '2');g.set('conaffinity','2' if g.get('name')=='floor' else '1')
E.indent(r);E.ElementTree(r).write(O/'robot.xml')
print('built',O/'robot.xml')
