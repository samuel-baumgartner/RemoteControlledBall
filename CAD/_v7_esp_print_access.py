"""Actual ESP under-leaf support cleanup, not an assumed narrow-gap route."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v5/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);b,uc,hw,v0,v1,n0,n1,web=bg.sf_esp_geom(p);u=uc+hw+p.board_fit;root=v1-14.5
frame=d.PendulumFrame.Shape.copy();sh={'frame':frame};pairs=[]
# X-up printing: this pick lies BELOW the active leaf's first u layer,
# in its exposed component-facing region, and exits above the entire ESP.
# Enter the leaf underside from the exposed component face, BELOW its first
# x-up layer; do not force a pick through the lower-reaching end barb.
for i,v in enumerate((root+3.,v1-10.,v1-5.,v1-1.)):
 key='leaf-front-'+str(i);start=App.Vector(u-.8,v,n1+8.);sh[key]=bg.placed(Part.makeCylinder(.65,n1+8.-(n0+n1)/2,start,App.Vector(0,0,-1)),b['th']);pairs.append((key,'frame'))
key='barb-from-above';sh[key]=bg.placed(Part.makeCylinder(.65,14.,App.Vector(uc+hw-1.4,v1-2.,(n0+n1)/2),App.Vector(0,1,0)),b['th']);pairs.append((key,'frame'))
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':q.volume,'bounds':q.bounds}for(a,bb),q in zip(pairs,rr)];r={'ready':all(q['volume']<.001 for q in rows),'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'tool_diameter_mm':1.3,'rows':rows,'leaf_local_bounds':{'u':[u,u+.8],'v':[root-1.3,v1+1.],'n':[n0-.1,n1+.1]},'scope':'Supports under the leaf body are cut from the exposed component face, throughfour1.3mm routes below its first x-up layer; barb support withdraws from above througha separate1.3mm corridor belowthe barb. Electronics absent. The narrow rear-spine gap lies beside the leaf and receives no support.'};(O/'esp_print_access.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
