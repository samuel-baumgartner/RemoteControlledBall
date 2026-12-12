"""Complete original-profile spools, transformed actual wraps/band/lay-in/full WS."""
import os,sys,json,ast,math,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
from _v8_practical_envelopes import make_envelopes
V=A.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);ct={}
for node in ast.parse((R/'_v8_practical.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):ct[t.id]=set(ast.literal_eval(node.value))
physical=ct['PRINTED']|ct['HARDWARE']
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
ss={n:world(n)for n in physical};sh=dict(ss);pairs=[];wires=[];bodies=[];bands=[];r={'ready':False,'candidate_sha256':sha(src),'generator_sha256':sha(b.__file__),'helper_sha256':sha(__file__),'spools':[],'batches':{},'unresolved':[]}
def write():(O/'practical_winders.json').write_text(json.dumps(r,indent=2))
def zero(v):return math.isfinite(v)and-1e-6<=v<=1e-5
def failure(k,e,t):r['exception']=str(e);write();sys.__excepthook__(k,e,t)
sys.excepthook=failure;write()
def batch(name,sh,pairs,capture=False):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if(q['volume']<.001 if capture else q['volume']>.001)];r['batches'][name]={'passed':not hits,'pair_count':len(pairs),'rows':rows,'hits':hits,'capture':capture}
 if hits:r['unresolved'].append({'batch':name,'hit_count':len(hits)})
 write();print('PRACTICAL_WINDER_BATCH',name,len(pairs),'hits',len(hits),flush=True)
def wrap(x,y0,y1,z):
 rr=4.3;P=V(x+rr,y0,z);path=Part.Wire([Part.makeLine(P,V(x+rr,y1,z)),Part.Arc(V(x+rr,y1,z),V(x,y1+rr,z),V(x-rr,y1,z)).toShape(),Part.makeLine(V(x-rr,y1,z),V(x-rr,y0,z)),Part.Arc(V(x-rr,y0,z),V(x,y0-rr,z),P).toShape()]);q=path.makePipeShell([Part.Wire([Part.makeCircle(1.1,P,V(0,1,0))])],True,False);assert q.isValid()and len(q.Solids)==1;return q,path.Length
for name,q in zip(('R','L','Main'),b.simple_winder_parts(p)):
 x,y0,y1,floor=b.sf_winder_specs(p)[name];working=b.practical_winder_working(p,name,q);missing=working.cut(ss['PendulumFrame'],1e-8).Volume;bodykey='completeWorkingSpool'+name;sh[bodykey]=working;bodies.append(bodykey);pairs.extend((bodykey,n)for n in physical-{'PendulumFrame'})
 low,length=wrap(x,y0,y1,floor+1.3);high,_=wrap(x,y0,y1,floor+3.7)
 middle=b.sf_stadium(x,y0,y1,5.4,floor+1.3,floor+3.7).cut(b.sf_stadium(x,y0,y1,3.2,floor+1.2,floor+3.8))
 rounded=low.fuse(middle,1e-8).fuse(high,1e-8);assert rounded.isValid()and len(rounded.Solids)==1
 bandkey='continuousRoundedBand'+name;sh[bandkey]=b.practical_winder_world(p,name,rounded);bands.append(bandkey);pairs.append((bandkey,'PendulumFrame'))
 rect=b.sf_stadium(x,y0,y1,5.55,floor+.1,floor+4.9).cut(b.sf_stadium(x,y0,y1,3.15,floor,floor+5.));rect=b.practical_winder_world(p,name,rect)
 row={'name':name,'coordinate_frame':'main-holder raw coordinates then exact rigid X rotation'if name=='Main'else'world','rigid_roof_rotation_deg':float(p.main_tilt)if name=='Main'else 0.,'core_radius_mm':3.,'flare_mm':7.,'continuous_cap_width_mm':20.,'cap_thickness_mm':1.5,'straight_span_mm':y1-y0,'full_working_height_mm':5.,'usable_rounded_band_height_mm':4.6,'wire_OD_mm':2.,'wire_clearance_envelope_OD_mm':2.2,'wire_centres_above_floor_mm':[1.3,3.7],'full_working_body_missing_mm3':missing,'diagnostic_extra_rectangular_band_Frame_common_mm3':rect.common(ss['PendulumFrame'],1e-8).Volume,'rounded_band_volume_error_mm3':rounded.Volume-length*(math.pi*1.1**2+2.2*2.4),'wraps':[]};r['spools'].append(row)
 for level,raw in((1.3,low),(3.7,high)):
  key='actual2mmWire'+name+str(level);sh[key]=b.practical_winder_world(p,name,raw);wires.append(key);pairs.extend((key,n)for n in physical);inside=sh[key].cut(sh[bandkey],1e-8).Volume;row['wraps'].append({'level':level,'length_mm':length,'outside_rounded_band_mm3':inside,'pipe_volume_error_mm3':raw.Volume-math.pi*1.1**2*length})
r['rounded_band_method']='Sweep the complete2.2mm oval tube continuously through centre heights1.3..3.7; rounded top/bottom plus full radial3.2..5.4 middle strip. Contains every2mm wire position through the band with0.1mm clearance. Extra rectangular corner occupancy is diagnostic only.'
batch('full_working_bodies_rounded_bands_and_actual_2mm_wraps_all_stock',sh,pairs)
early={'PendulumFrame','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','MainMotor','MainGear'};pairs=[];targets=[]
for name,(x,y0,y1,floor)in b.sf_winder_specs(p).items():
 if name=='Main':point=V(x,y1+4.3,floor+1.3);direction=V(0,1,0);length=20.
 else:
  sg=-1 if name=='L'else 1;point=V(x+sg*4.3,(y0+y1)/2,floor+1.3);direction=V(sg,0,0);length=35.
 if name=='Main':rot=A.Rotation(V(1,0,0),p.main_tilt);point=rot.multVec(point);direction=rot.multVec(direction)
 for radius in(.65,1.1):
  key='openLayIn'+name+str(radius);sh[key]=Part.makeCylinder(radius,length,point,direction);pairs.extend((key,n)for n in early)
  if radius==1.1:targets.append((key,'actual2mmWire'+name+'1.3'))
batch('actual_transformed_2mm_wire_and1p3_pick_open_lay_in',sh,pairs);batch('lay_in_reaches_actual_wire_material',sh,targets,True)
envs,r['continuous_WS_enclosure']=make_envelopes(b,p,ss);sh.update(envs);pairs=[(key,n)for key in envs for n in wires+bodies+bands];batch('complete_continuous_required_WS_all_spools_wraps_and_rounded_bands',sh,pairs)
r['ready']=not r['unresolved']and all(zero(q['full_working_body_missing_mm3'])and abs(q['rounded_band_volume_error_mm3'])<.05 and all(zero(w['outside_rounded_band_mm3'])and abs(w['pipe_volume_error_mm3'])<.05 for w in q['wraps'])for q in r['spools']);write();print('PRACTICAL_WINDERS_READY',r['ready'],flush=True)
