"""Exact saved simplifiedV7 audit; retains every signed labeled collision result."""
import os,sys,json,math,ast,itertools,hashlib,re
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_simple,ballgen7_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;contract={}
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE'];src=R/'revision_layout_v7/candidate/Ball_v7.FCStd';meta=json.loads(src.with_name('layout_build.json').read_text());assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['candidate_sha256'];assert b._GENERATOR_REVISION==meta['generator_sha256']
d=A.openDocument(str(src));p=d.Params;m=d.Motion;pp=b.P(p)
report={'ready':False,'candidate_sha256':meta['candidate_sha256'],'generator_sha256':b._GENERATOR_REVISION,'checks':{},'unexpected_hits':[],'intentional':[]}
def write():(O/'layout_audit.json').write_text(json.dumps(report,indent=2))
def failure(t,e,tb):report['exception']=str(e);write();sys.__excepthook__(t,e,tb)
sys.excepthook=failure

def shape(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
sh={n:shape(n)for n in physical}
def batch(label,shapes,pairs,mode='clear'):
 res=check_pairs(shapes,pairs,workers=2);rows=[]
 for(a,bb),v in zip(pairs,res):
  assert math.isfinite(v.volume)and v.volume>=-1e-6
  row={'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds};rows.append(row)
  if mode=='capture':
   if v.volume<=.001:report['unexpected_hits'].append({'batch':label,'failure':'missing positive capture',**row})
  elif v.volume>.03:
   if label=='static'and{a,bb}=={'PendulumFrame','GArmPlateR'}and 2.8<v.volume<3.8:report['intentional'].append({'classification':'unchanged fixed-sun split-snap bounded2.8..3.8mm3',**row})
   elif label.startswith('ws')and a.endswith('BatteryCase')and bb in('GSwitchA','GSwitchB')and 3.<v.volume<3.7:report['intentional'].append({'classification':'existing endstop plunger compression',**row})
   else:report['unexpected_hits'].append({'batch':label,**row})
 report['checks'][label]={'count':len(rows),'rows':rows,'complete':len(rows)==len(pairs)};write();return rows

batch('static',sh,list(itertools.combinations(sorted(physical),2)))
# Actual saved motion, including all new parts as fixed chassis members.
ws={'BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'}
ss=dict(sh);pairs=[]
for ang in range(-90,91,3):
 m.swing=ang;d.recompute()
 for n in ws:
  key=f'sw{ang}:{n}';ss[key]=shape(n)
  for other in physical-ws:pairs.append((key,other))
m.swing=0.;d.recompute();batch('ws_full',ss,pairs)
# Independent half-steps targeted to all changed frame/cassette members.
ss={n:sh[n]for n in ('PendulumFrame','MainMotor','MainGear','GArmLidL','GBoard_steck','Battery')};pairs=[]
for ang in(-88.5,-76.5,-61.5,-43.5,-22.5,-1.5,1.5,22.5,43.5,61.5,76.5,88.5):
 m.swing=ang;d.recompute()
 for n in ws:
  key=f'half{ang}:{n}';ss[key]=shape(n)
  for other in('PendulumFrame','MainMotor','MainGear','GArmLidL','GBoard_steck','Battery'):pairs.append((key,other))
m.swing=0.;d.recompute();batch('ws_half',ss,pairs)
# Actual side-input and output poses against the changed frame/ports/roots.
ss=dict(sh);pairs=[]
for side in('R','L'):
 moving={stem+side for stem in('GArmGear','GSideExt','GArm','GArmSpacer','GArmPinion','SideMotor')}
 for angle in range(0,361,15):
  setattr(m,'arm_angle_'+side.lower(),angle);d.recompute();tag=f'side{side}{angle}:'
  for n in moving:ss[tag+n]=shape(n)
  for n in moving:
   for other in physical-{n}:
    if other in moving and other<n:continue
    pairs.append((tag+n,tag+other if other in moving else other))
 setattr(m,'arm_angle_'+side.lower(),0.);d.recompute()
batch('side_full_output_and_input_rotation',ss,pairs)
# Gear teeth remain in the existing ring plane while the hub spans to the
# centered real stock shaft. Actual document motion checks every phase.
ss=dict(sh);pairs=[]
for angle in range(0,361,10):
 m.shell_angle=angle/3.;d.recompute()
 for n in ('MainGear','MainMotor','ShellRightJ','ShellLeftJ'):
  ss[f'phase{angle}:{n}']=shape(n)
 for other in physical-{'MainGear','MainMotor','ShellRightJ','ShellLeftJ'}:pairs.append((f'phase{angle}:MainGear',other))
 pairs.extend(((f'phase{angle}:MainGear',f'phase{angle}:MainMotor'),(f'phase{angle}:MainGear',f'phase{angle}:ShellRightJ'),(f'phase{angle}:MainGear',f'phase{angle}:ShellLeftJ')))
m.shell_angle=0.;d.recompute();batch('centered_main_full_rotation',ss,pairs)
# Positive axial pinion capture at every15degree rotor phase.
ss={'fork':sh['GMainFork']};pairs=[];c=b.sf_main_center(pp)
for angle in range(0,360,15):
 for dx in(-1.,1.):
  key=f'capture{angle}:{dx}';q=sh['MainGear'].copy();q.rotate(c,V(1,0,0),angle);q.translate(V(dx,0,0));ss[key]=q;pairs.append((key,'fork'))
batch('centered_main_axial_capture',ss,pairs,'capture')
# Exact rooted integral head, bearing pass, pinched arm installation and pull capture.
ss=dict(sh);pairs=[];release=[]
for sx,side in((1,'R'),(-1,'L')):
 for rel in(0.,.15,.3,.45,.6):
  n=f'head{side}{rel}';ss[n]=b.side_ext(pp,sx,rel);release.append({'name':n,'valid':ss[n].isValid(),'solids':len(ss[n].Solids),'volume':ss[n].Volume})
 for dx in(0.,.5,1.,2.,3.,5.,8.,12.,20.,35.):
  n=f'arm_entry{side}{dx}';ss[n]=sh['GArm'+side].copy();ss[n].translate(V(sx*dx,0,0));pairs.append((n,'head'+side+'0.6'))
 for dx in(0.,1.,3.,6.,10.,15.,20.,30.,45.,60.):
  n=f'bearing_entry{side}{dx}';ss[n]=sh['PoleBearing'+side].copy();ss[n].translate(V(sx*dx,0,0));pairs.append((n,'head'+side+'0.0'))
batch('head_install',ss,pairs);report['checks']['rooted_head_states']=release;assert all(q['valid']and q['solids']==1 for q in release)
ss={};pairs=[]
for sx,side in((1,'R'),(-1,'L')):
 ss['head'+side]=b.side_ext(pp,sx)
 for dx in(.5,1.):
  n=f'pull{side}{dx}';ss[n]=sh['GArm'+side].copy();ss[n].translate(V(sx*dx,0,0));pairs.append((n,'head'+side))
batch('head_positive_capture',ss,pairs,'capture')
# Actual shaft/end-pinches remain outside arm and shell, with1.3mm tool access.
ss=dict(sh);pairs=[]
for sx,side in((1,'R'),(-1,'L')):
 x=sx*(b.arm_x(pp)[4]+.7)
 for sign in(-1,1):
  n=f'pinch{side}{sign}';ss[n]=Part.makeCylinder(.65,30.,V(x,0,sign*3.),V(0,0,sign))
  for other in physical-{'GSideExt'+side}:pairs.append((n,other))
batch('head_tool',ss,pairs)
# Restored one-piece winders: connected cables lower around the outside lip,
# then tighten below it. No connector is threaded through a printed aperture.
def loop_wire(g,r,z):
 x=g['x'];ya,yb=g['ys'];edges=[Part.makeLine(V(x+r,ya,z),V(x+r,yb,z)),Part.Arc(V(x+r,yb,z),V(x,yb+r,z),V(x-r,yb,z)).toShape(),Part.makeLine(V(x-r,yb,z),V(x-r,ya,z)),Part.Arc(V(x-r,ya,z),V(x,ya-r,z),V(x+r,ya,z)).toShape()]
 path=Part.Wire(edges);profile=Part.Wire([Part.makeCircle(g['wire']/2,V(x+r,ya,z),V(0,1,0))]);out=path.makePipeShell([profile],True,False);assert out.isValid()and len(out.Solids)==1;return out
ss=dict(sh);pairs=[];rest={};records=b.winder_records(pp)
for name,g in records.items():
 rr=pp.winder_radius+g['wire']/2+.25;re=pp.winder_radius+min(pp.winder_flare,.8)+g['wire']/2+.3;ze=g['z1']-min(pp.winder_flare,.8)-pp.winder_lip-g['wire']/2-.25
 rest[name]=loop_wire(g,rr,ze)
 for n,wire in [('rest',rest[name])]+[(f'lay{lift}',loop_wire(g,re,ze+lift))for lift in(0.,2.,5.,10.,20.,40.)]+[(f'tight{fraction}',loop_wire(g,re+(rr-re)*fraction,ze))for fraction in(.25,.5,.75)]:
  key='wire'+name+n;ss[key]=wire
  for other in (physical if n=='rest' else physical-{'ShellRightJ','ShellLeftJ','GArmR','GArmL'}):pairs.append((key,other))
batch('restored_winder_wire_entry',ss,pairs)
ss={'wire'+n:q for n,q in rest.items()};pairs=[]
for ang in range(-90,91,3):
 for n in ws:
  key=f'wire_swing{ang}{n}';ss[key]=b.ry(sh[n],ang)
  for name in rest:pairs.append(('wire'+name,key))
batch('restored_winder_wire_full_swing',ss,pairs)

# All usable main-coil heights, plus positive floor/lip capture. The actual
# 6mm loading/root gap is not inferred from the construction feature alone.
ss=dict(sh);pairs=[];g=records['Main'];rr=pp.winder_radius+g['wire']/2+.25
ss['ESPHeaderHousings']=b.esp_free(pp)
for z in(44.75,46.5,48.5,50.5,52.5,55.45):
 key='main_full_band'+str(z);ss[key]=loop_wire(g,rr,z)
 for other in physical|{'ESPHeaderHousings'}:pairs.append((key,other))
batch('main_entire_usable_winding_band',ss,pairs)
ss={'frame':sh['PendulumFrame']};pairs=[]
for key,z in(('bottom',44.25),('top',56.70)):
 ss[key]=loop_wire(g,rr,z);pairs.append((key,'frame'))
batch('main_winder_floor_and_lip_capture',ss,pairs,'capture')
report['checks']['saved_shapes']={n:{'valid':s.isValid(),'solids':len(s.Solids)}for n,s in sh.items()};report['ready']=not report['unexpected_hits']and all(q.get('complete',True)for q in report['checks'].values()if isinstance(q,dict));write();print('V7 exact simplified audit ready=',report['ready'],'issues=',len(report['unexpected_hits']),flush=True)
