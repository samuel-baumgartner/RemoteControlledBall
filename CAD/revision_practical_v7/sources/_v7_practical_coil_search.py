"""Whole-coil placement search, no native changes or desktop recompute."""
import os,sys,json,itertools,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'revision_integral_v7/candidate/Ball_v7.FCStd'));p=b.P(d.Params)
class P:
 def __init__(self,dx,dy,dz,span):self.practical_coil_span=span;self.practical_coil_dx=dx;self.practical_coil_dy=dy;self.practical_coil_dz=dz
 def __getattr__(self,k):return getattr(p,k)
sh={'cut':d.GArmDriveCut.Shape.copy(),'cap':b.cap_clip(p,1),'shell':d.ShellRightJ.Shape.copy()};rows=[];pairs=[];valid=[]
for dx,dy,dz,span in itertools.product((0.,),(0.,2.,4.),(0.,2.,4.),(10.,14.,18.,20.)):
 pp=P(dx,dy,dz,span);q=b.top_winder(pp,1);row={'offset':[dx,dy,dz],'span':span,'native_cut_volume':q.common(sh['cut']).Volume,'cap_overlap_volume':q.common(sh['cap']).Volume,'shell_overlap_volume':q.common(sh['shell']).Volume,'old_frame_root_overlap':q.common(d.PendulumFrame.Shape).Volume};rows.append(row)
 if max(row[k]for k in('native_cut_volume','cap_overlap_volume','shell_overlap_volume'))<.001 and row['old_frame_root_overlap']>1.:
  n='coil'+str(len(valid));sh[n]=q;row['name']=n;valid.append(row)
(O/'coil_search_progress.json').write_text(json.dumps({'rows':rows,'valid_static':valid},indent=2));print('STATIC_VARIANTS',valid,flush=True)
for angle in range(-90,91,3):
 n='moving'+str(angle);sh[n]=b.ry(d.BatteryCase.Shape,angle)
 for row in valid:pairs.append((row['name'],n))
rr=check_pairs(sh,pairs,workers=2)
for row in valid:
 row['motion_hits']=[{'pose':bb,'volume':v.volume}for(a,bb),v in zip(pairs,rr)if a==row['name']and v.volume>.01]
(O/'coil_search.json').write_text(json.dumps({'complete':len(rr)==len(pairs),'rows':rows,'valid_static':valid},indent=2));print('COIL_SEARCH',valid,flush=True)
