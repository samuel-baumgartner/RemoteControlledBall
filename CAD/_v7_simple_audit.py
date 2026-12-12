"""Exact saved simplifiedV7 audit; retains every signed labeled collision result."""
import os,sys,json,math,ast,itertools,hashlib,re
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_screwfree,ballgen7_simple as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;contract={}
for node in ast.parse((R/'_v7_simple.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE'];src=R/'revision_simple_v7/candidate/Ball_v7.FCStd';meta=json.loads(src.with_name('v7_simple_build.json').read_text());assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['candidate_sha256'];assert b._GENERATOR_REVISION==meta['generator_sha256']
d=A.openDocument(str(src));p=d.Params;m=d.Motion;pp=b.P(p)
report={'ready':False,'candidate_sha256':meta['candidate_sha256'],'generator_sha256':b._GENERATOR_REVISION,'checks':{},'unexpected_hits':[],'intentional':[]}
def write():(O/'v7_simple_audit.json').write_text(json.dumps(report,indent=2))
def failure(t,e,tb):report['exception']=str(e);write();sys.__excepthook__(t,e,tb)
sys.excepthook=failure

def shape(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
sh={n:shape(n)for n in physical}
def batch(label,shapes,pairs,mode='clear'):
 res=check_pairs(shapes,pairs,workers=3);rows=[]
 for(a,bb),v in zip(pairs,res):
  assert math.isfinite(v.volume)and v.volume>=0
  row={'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds};rows.append(row)
  if mode=='capture':
   if v.volume<=.001:report['unexpected_hits'].append({'batch':label,'failure':'missing positive capture',**row})
  elif v.volume>.03:
   if label=='static'and{a,bb}=={'PendulumFrame','GArmPlateR'}and 2.8<v.volume<3.8:report['intentional'].append({'classification':'unchanged fixed-sun split-snap bounded2.8..3.8mm3',**row})
   elif label.startswith('ws')and a.endswith('BatteryCase')and bb in('GSwitchA','GSwitchB')and 3.<v.volume<3.7:report['intentional'].append({'classification':'existing endstop plunger compression',**row})
   else:report['unexpected_hits'].append({'batch':label,**row})
 report['checks'][label]={'count':len(rows),'rows':rows,'complete':len(rows)==len(pairs)};write();return rows

# Unchanged drive/shell bodies must match the retained already validated model.
assert Path(b.__file__).read_bytes().startswith(Path(ballgen7_screwfree.__file__).read_bytes())
old_doc=A.openDocument(str(R/'validation_v7_screwfree/parent_candidate_v5/Ball_v7.FCStd'))
def norm_brep(s):
 def num(m):
  q=round(float(m.group()),9)
  return format(0. if q==0 else q,'.9f')
 return hashlib.sha256(re.sub(r'(?<![A-Za-z_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?',num,s.exportBrepToString()).encode()).hexdigest()
unchanged={}
for n in physical-{'PendulumFrame','GSideExtR','GSideExtL','GTrimCassette','GTrimCover','GBallast'}:
 ob=old_doc.getObject(n);ss=ob.Shape.copy();ss.Placement=ob.getGlobalPlacement().multiply(ob.Placement.inverse()).multiply(ss.Placement)
 unchanged[n]=norm_brep(ss)==norm_brep(sh[n])
report['checks']['unchanged_body_brep_1e9_mm']=unchanged
A.closeDocument(old_doc.Name);A.setActiveDocument(d.Name)
assert all(unchanged.values()),'Untouched physical geometry differs: '+str([n for n,v in unchanged.items()if not v])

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
ss={n:sh[n]for n in ('PendulumFrame','GTrimCassette','GTrimCover','GBallast')};pairs=[]
for ang in(-88.5,-76.5,-61.5,-43.5,-22.5,-1.5,1.5,22.5,43.5,61.5,76.5,88.5):
 m.swing=ang;d.recompute()
 for n in ws:
  key=f'half{ang}:{n}';ss[key]=shape(n)
  for other in('PendulumFrame','GTrimCassette','GTrimCover','GBallast'):pairs.append((key,other))
m.swing=0.;d.recompute();batch('ws_half',ss,pairs)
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
# Every indexed cassette pose, fully rooted leaf release and actual slide route.
ss={n:s for n,s in sh.items()if n not in('GTrimCassette','GTrimCover','GBallast','ShellRightJ','ShellLeftJ')};pairs=[];states=[]
for index in(0,1,2):
 p.trim_index=index
 for rel in(0.,.4,.8,1.2,1.6):
  n=f'pod{index}r{rel}';ss[n]=b.simple_trim_cassette(pp,rel);states.append({'name':n,'valid':ss[n].isValid(),'solids':len(ss[n].Solids),'volume':ss[n].Volume})
  for other in physical-{'GTrimCassette','GTrimCover','GBallast'}:ss[other]=sh[other];pairs.append((n,other))
 for n,s in [('cover',b.simple_trim_cover(pp)),('coins',b.simple_trim_coins(pp))]:
  tag=f'{n}{index}';ss[tag]=s
  for other in physical-{'GTrimCassette','GTrimCover','GBallast'}:pairs.append((tag,other))
 # Actual exposed paddle is hooked from its−X side and pulled toward−Y.
 # Both external arms and shell halves are removed before this service step.
 for release in(0.,.4,.8,1.2,1.6):
  tool=f'index_tool{index}r{release}';cx=b.trim_center(pp)-16.2;ss[tool]=Part.makeCylinder(.65,cx-2.5+120.,V(-120.,2.1-release,-44.4),V(1,0,0))
  for other in physical-{'GTrimCassette','GTrimCover','GBallast','ShellRightJ','ShellLeftJ','GArmR','GArmL'}:pairs.append((tool,other))
p.trim_index=1
for dx in(0.,-2.,-4.,-6.,-9.,-12.,-16.,-20.,-25.,-30.,-40.,-55.,-75.):
 for stem,shape0 in [('pod',b.simple_trim_cassette(pp,1.6)),('cover',b.simple_trim_cover(pp)),('coins',b.simple_trim_coins(pp))]:
  n=f'{stem}_entry{dx}';ss[n]=shape0.copy();ss[n].translate(V(dx,0,0))
  for other in physical-{'GTrimCassette','GTrimCover','GBallast','ShellRightJ','ShellLeftJ','GArmR','GArmL'}:pairs.append((n,other))
batch('cassette_indices_release_and_entry',ss,pairs)
tool_contact=[]
for index in(0,1,2):
 for release in(0.,.4,.8,1.2,1.6):tool_contact.append((f'index_tool{index}r{release}',f'pod{index}r{release}'))
batch('index_tools_touch_actual_paddles',ss,tool_contact,'capture')
report['checks']['rooted_cassette_states']=states;assert all(q['valid']and q['solids']==1 for q in states)
# Positive rail/index capture in every escape direction, with loaded cover fitted.
ss={'frame':sh['PendulumFrame'],'cover':sh['GTrimCover'],'case':sh['GTrimCassette']};pairs=[]
for i,vec in enumerate((V(.7,0,0),V(-.7,0,0),V(0,.7,0),V(0,-.7,0),V(0,0,.7),V(0,0,-.7))):
 n='pod_escape'+str(i);ss[n]=sh['GTrimCassette'].copy();ss[n].translate(vec);pairs.append((n,'frame'))
for i,vec in enumerate((V(.7,0,0),V(-.7,0,0),V(0,.7,0),V(0,-.7,0),V(0,0,.7),V(0,0,-.7))):
 n='coins_escape'+str(i);ss[n]=sh['GBallast'].copy();ss[n].translate(vec);pairs.append((n,'cover'if i==3 else'case'))
batch('cassette_coin_positive_capture',ss,pairs,'capture')

# Optional1g fine trim: a10Rp replacing the first20Rp stays captive.
ss={'fineblock':Part.makeCompound([sh['GTrimCassette'],sh['GTrimCover']]+list(sh['GBallast'].Solids)[1:])};pairs=[]
small=Part.makeCylinder(9.575,1.45,V(b.trim_center(pp),float(p.trim_y0)+.2,float(p.trim_z)),V(0,1,0))
for i,v in enumerate((V(1.6,0,0),V(-1.6,0,0),V(0,.7,0),V(0,-.7,0),V(0,0,1.6),V(0,0,-1.6))):
 n='fine_escape'+str(i);ss[n]=small.copy();ss[n].translate(v);pairs.append((n,'fineblock'))
batch('optional_fine_coin_capture',ss,pairs,'capture')

# Cover service outside the frame; real hooks/roots, no blocker deletion.
ss={'case':sh['GTrimCassette'],'coins':sh['GBallast']};pairs=[];states=[]
for rel in(0.,.2,.4,.6,.8):
 n=f'cap_rel{rel}';ss[n]=b.simple_trim_cover(pp,rel);states.append({'name':n,'valid':ss[n].isValid(),'solids':len(ss[n].Solids),'volume':ss[n].Volume});pairs.extend(((n,'case'),(n,'coins')))
for dy in(0.,-.5,-1.,-2.,-4.,-8.,-15.,-30.):
 n=f'cap_entry{dy}';ss[n]=b.simple_trim_cover(pp,.8);ss[n].translate(V(0,dy,0));pairs.extend(((n,'case'),(n,'coins')))
batch('cover_service',ss,pairs);report['checks']['rooted_cover_states']=states
# Rail/new winding bodies against stock vertical side-module installation.
ss={n:sh[n]for n in('PendulumFrame','GTrimCassette','GTrimCover','GBallast')};pairs=[]
for side in('R','L'):
 for lift in(0.,2.,5.,10.,20.,35.,50.,75.,100.):
  for stem in('SideMotor','GArmLid'):
   n=f'{stem}{side}up{lift}';ss[n]=sh[stem+side].copy();ss[n].translate(V(0,0,lift))
   for other in('GTrimCassette','GTrimCover','GBallast'):pairs.append((n,other))
   if stem=='SideMotor':pairs.append((n,'PendulumFrame'))
batch('side_modules_rail_entry',ss,pairs)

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

report['checks']['saved_shapes']={n:{'valid':s.isValid(),'solids':len(s.Solids)}for n,s in sh.items()};report['mass_balance']=meta['mass_balance'];report['ready']=not report['unexpected_hits']and all(q.get('complete',True)for q in report['checks'].values()if isinstance(q,dict));write();print('V7 exact simplified audit ready=',report['ready'],'issues=',len(report['unexpected_hits']),flush=True)
