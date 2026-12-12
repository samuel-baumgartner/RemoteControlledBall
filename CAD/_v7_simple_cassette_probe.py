"""Validate open slide cassette and actual released leaves against stock CAD."""
import os,sys,json,ast,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_screwfree as old,ballgen7_simple as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v7.FCStd'));p=d.Params
for n,v in [('trim_x',-37.),('trim_z',-67.),('trim_y0',-24.4),('trim_coin_count',26),('trim_index',0)]:
 if n not in p.PropertiesList:p.addProperty('App::PropertyInteger'if n in('trim_coin_count','trim_index')else'App::PropertyFloat',n,'Balance trim')
 setattr(p,n,v)
pp=b.P(p);sh={};names=[]
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):names+=list(ast.literal_eval(node.value))
for n in names:
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);sh[n]=s
base=sh['PendulumFrame'];z,y=pp.trim_z,pp.trim_y0;relief=b.box(pp.trim_x-6-11.7,pp.trim_x+6+11.7,y-3.2,y+2.4+26*1.45+2.5,z-11.7,z+11.7)
frame=base.cut(relief).fuse(b.simple_trim_rail(pp));sh['FrameNew']=frame
report={'ready':False,'frame':{'valid':frame.isValid(),'solids':len(frame.Solids),'vol':frame.Volume,'rail_overlap':base.common(b.simple_trim_rail(pp)).Volume},'parts':[]};pairs=[]
for n in names:
 if n!='PendulumFrame':pairs.append(('FrameNew',n))
for ix in(-2,0,2):
 p.trim_index=ix
 for rel in(0.,.4,.8,1.2,1.6):
  n=f'case{ix}r{rel}';ss=b.simple_trim_cassette(pp,rel);sh[n]=ss;report['parts'].append({'name':n,'valid':ss.isValid(),'solids':len(ss.Solids),'vol':ss.Volume});pairs.append((n,'FrameNew'))
  if rel==0:
   for stock in names:
    if stock!='PendulumFrame':pairs.append((n,stock))
 for rel in(0.,.2,.4,.6,.8):
  n=f'cover{ix}r{rel}';ss=b.simple_trim_cover(pp,rel);sh[n]=ss;report['parts'].append({'name':n,'valid':ss.isValid(),'solids':len(ss.Solids),'vol':ss.Volume});pairs.append((n,'FrameNew'));pairs.append((n,f'case{ix}r0.0'))
  if rel==0:
   for stock in names:
    if stock!='PendulumFrame':pairs.append((n,stock))
res=check_pairs(sh,pairs,workers=3);report['pairs']=[{'a':a,'b':bb,'volume':r.volume,'bounds':r.bounds}for(a,bb),r in zip(pairs,res)];report['hits']=[r for r in report['pairs']if r['volume']>.01]
report['ready']=frame.isValid()and len(frame.Solids)==1 and all(r['valid']and r['solids']==1 for r in report['parts'])and not report['hits']
(O/'v7_cassette_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items()if k!='pairs'}),flush=True)
for n in('FrameNew','case0r0.0','cover0r0.0'):sh[n].exportBrep(str(O/(n+'.brep')))
