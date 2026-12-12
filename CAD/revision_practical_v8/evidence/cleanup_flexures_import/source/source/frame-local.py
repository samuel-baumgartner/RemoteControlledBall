import os,re,json,collections,math
from pathlib import Path
from shapely.geometry import LineString,box,Point
from shapely.ops import unary_union
R=Path(os.environ['RUN']);S=R.parent/'support-removal-20261105T223053Z';B=R.parent/'slicer-validation-20261105T214840Z'
rois={'wall':box(140,93,166,99),'tray':box(80,30,110,54)}
def parse(path):
 pos=dict(X=0.,Y=0.,Z=0.,E=0.);kind='';h=.2;w=.4;rel=True;rows=[];previous=False;arcs=0
 for number,line in enumerate(path.open(),1):
  if line.startswith(';TYPE:'):kind=line.strip()[6:]
  if line.startswith(';HEIGHT:'):h=float(line.split(':')[1])
  if line.startswith(';WIDTH:'):w=float(line.split(':')[1])
  if line.startswith('M83'):rel=True
  if line.startswith('M82'):rel=False
  if line.startswith('G92'):
   for k,v in re.findall(r'([XYZE])(-?[0-9.]+)',line):pos[k]=float(v)
   continue
  if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):continue
  d={k:float(v)for k,v in re.findall(r'([XYZEIJ])(-?[0-9.]+)',line)};end={k:d.get(k,pos[k])for k in pos};e=d.get('E',0)if rel else end['E']-pos['E'];a=(pos['X'],pos['Y']);b=(end['X'],end['Y']);z=end['Z'];points=[a,b]
  if line.startswith(('G2 ','G3 ')) and ('I'in d or 'J'in d):
   c=(a[0]+d.get('I',0),a[1]+d.get('J',0));rad=math.dist(a,c);aa=math.atan2(a[1]-c[1],a[0]-c[0]);bb=math.atan2(b[1]-c[1],b[0]-c[0]);ang=(bb-aa)%(2*math.pi)if line.startswith('G3')else-((aa-bb)%(2*math.pi));n=max(2,math.ceil(abs(ang)/max(.001,2*math.acos(max(-1,1-.005/max(rad,.005))))));points=[(c[0]+rad*math.cos(aa+ang*i/n),c[1]+rad*math.sin(aa+ang*i/n))for i in range(n+1)];points[-1]=b;arcs+=1
  depositing=e>0 and math.dist(a,b)>1e-6
  if depositing and 52<=z<=140:
   linegeo=LineString(points)
   for roi,mask in rois.items():
    if linegeo.intersects(mask):rows.append(dict(z=round(z,4),h=h,w=w,kind=kind,line=number,p=linegeo.buffer(w/2+.006,quad_segs=8).intersection(mask),a=a,b=b,start=not previous,roi=roi,center=linegeo))
  previous=depositing;pos.update({k:end[k]for k in ['X','Y','Z']});pos['E']=pos['E']+e if rel else end['E']
 return rows,arcs
base,ba=parse(B/'output/PendulumFrame_baseline_DIAGNOSTIC_NOT_FOR_PRINTER.gcode');wide,wa=parse(S/'output/PendulumFrame_segmented-wide_DIAGNOSTIC.gcode')
def layer(rows,support):
 groups=collections.defaultdict(list)
 for x in rows:
  if x['kind'].startswith('Support material')==support:groups[(x['roi'],x['z'])].append(x['p'])
 return {k:unary_union(v)for k,v in groups.items()}
bs=layer(base,True);ws=layer(wide,True);wm=layer(wide,False);empty=box(0,0,0,0);changed={k:p.difference(ws.get(k,empty))for k,p in bs.items()};hits=[];starts=[];earlier={}
for x in wide:
 if x['kind'].startswith('Support material'):continue
 roi=x['roi'];z=x['z'];prev=wm.get((roi,round(z-x['h'],4)),empty);support=unary_union([p for (rr,zz),p in ws.items()if rr==roi and z-.65<=zz<=z-.19]);removed=unary_union([p for (rr,zz),p in changed.items()if rr==roi and z-.65<=zz<=z-.19]);unbacked=x['p'].difference(prev.buffer(.05)).intersection(removed)
 if unbacked.area>.02:
  anchor=unary_union([prev,support,earlier.get((roi,z),empty)]).buffer(.05);row=dict(roi=roi,z=z,gcode_line=x['line'],kind=x['kind'],start=x['start'],a=x['a'],b=x['b'],removed_support_under_area_mm2=unbacked.area,endpoint_anchor=[anchor.intersects(Point(x['a'])),anchor.intersects(Point(x['b']))],length_mm=x['center'].length);hits.append(row)
  if x['start'] and not row['endpoint_anchor'][0]:starts.append(row)
 earlier[(roi,z)]=unary_union([earlier.get((roi,z),empty),x['p']])
wall=unary_union([x['p']for x in wide if x['roi']=='wall'and x['kind'].startswith('Support material')and 82.6<=x['z']<=83.2]).intersection(box(140,95.6,165,96.857));left=wall.intersection(box(140,95.6,155,96.857));right=wall.intersection(box(155,95.6,165,96.857));gap=right.bounds[0]-left.bounds[2]
out=dict(scope='Only named residual wall and tray ROIs, z52..140; affected underside segments checked against prior model layer, still-present support and earlier local same-layer deposits. No full model gate rerun.',rois={k:list(v.bounds)for k,v in rois.items()},arc_chord_error_mm=.005,arcs=[ba,wa],buffer_margin_mm=.006,mesh_export_deflection_mm=.025,wall_channel=dict(z=[82.6,83.2],y=[95.6,96.857],gap_mm=gap,pick_mm=1.3,net_mm=gap-1.3,net_after_two_export_deflections_mm=gap-1.3-.05),affected_model_segments=len(hits),unanchored_path_starts=starts,affected_model_examples=hits[:40],limitations=['Endpoint geometric anchoring is necessary, not sufficient for PETG bridge stability.','Unanchored local starts may connect to model outside ROI; source coordinates identify followup.','No support fragmentation or native-clear extraction sequence certified by this coverage check.'])
(R/'output/frame-local.json').write_text(json.dumps(out,indent=2));print('DONE',len(hits),len(starts),gap,flush=True)
