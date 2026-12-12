from pathlib import Path
import os,re,json,collections,importlib.util,math
import trimesh
from shapely.geometry import LineString,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
R=Path(os.environ['RUN']);S=R.parent/'support-removal-20261105T223053Z';B=R.parent/'slicer-validation-20261105T214840Z';sp=importlib.util.spec_from_file_location('a',B/'source/analyze-fast.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
pos=dict(X=0.,Y=0.,Z=0.);kind='';h=.2;w=.4;groups=collections.defaultdict(list);arcs=[]
for no,line in enumerate((S/'output/PendulumFrame_segmented-wide_DIAGNOSTIC.gcode').open(),1):
 if line.startswith(';TYPE:'):kind=line.strip()[6:]
 if line.startswith(';HEIGHT:'):h=float(line.split(':')[1])
 if line.startswith(';WIDTH:'):w=float(line.split(':')[1])
 if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):continue
 d={k:float(v)for k,v in re.findall(r'([XYZEIJ])(-?[0-9.]+)',line)};end={k:d.get(k,pos[k])for k in pos}
 if kind.startswith('Support material')and d.get('E',0)>0 and 82.6<=end['Z']<=138.6 and min(pos['X'],end['X'])<=164.5 and max(pos['X'],end['X'])>=143.5 and min(pos['Y'],end['Y'])<=97.1 and max(pos['Y'],end['Y'])>=95.3:
  pts=[(pos['X'],pos['Y']),(end['X'],end['Y'])]
  if line.startswith(('G2 ','G3 ')):
   arcs.append(no);aa0,bb0=pts;c=(aa0[0]+d.get('I',0),aa0[1]+d.get('J',0));rad=math.dist(aa0,c);aa=math.atan2(aa0[1]-c[1],aa0[0]-c[0]);bb=math.atan2(bb0[1]-c[1],bb0[0]-c[0]);ang=(bb-aa)%(2*math.pi)if line.startswith('G3')else-((aa-bb)%(2*math.pi));nn=max(2,math.ceil(abs(ang)/max(.001,2*math.acos(max(-1,1-.005/max(rad,.005))))));pts=[(c[0]+rad*math.cos(aa+ang*i/nn),c[1]+rad*math.sin(aa+ang*i/nn))for i in range(nn+1)];pts[-1]=bb0
  groups[(round(end['Z'],4),h)].append(LineString(pts).buffer(w/2+.006,quad_segs=8))
 pos=end
nodes=[]
for(z,h),ps in sorted(groups.items()):
 for p in a.polys(unary_union(ps)):nodes.append((z-h,z,p))
parent=list(range(len(nodes)))
def rt(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for i,(lo,hi,p)in enumerate(nodes):
 for j in range(i-1,-1,-1):
  ll,hh,q=nodes[j]
  if hh<lo-.025:break
  if hh>hi-.001:continue
  if p.intersects(q):parent[rt(i)]=rt(j)
cc=collections.defaultdict(list)
for i,v in enumerate(nodes):cc[rt(i)].append(v)
rows=[];wallbox=box(143.82,95.6,164.125,96.857)
for k,ss in cc.items():
 u=unary_union([v[2]for v in ss]);bb=u.bounds;rows.append(dict(id=k,slabs=len(ss),z=[min(v[0]for v in ss),max(v[1]for v in ss)],xy=list(bb),outside_named_wall_area_mm2=u.difference(wallbox.buffer(.001)).area,volume_mm3=sum((hi-lo)*p.area for lo,hi,p in ss)))
(R/'output/frame-wall-pieces.json').write_text(json.dumps(dict(pieces=rows,arc_lines_decoded_0p005mm=arcs,scope='Connected deposited substructures within named wall z82.6..138.6. Full extrusion segments retained, not clipped. Any crossing boundary or connection above/below scope prevents treating a substructure as a complete removable piece. No fracture authorization.'),indent=2));print('DONE',len(nodes),len(rows),len(arcs),flush=True)
