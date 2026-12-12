import os,sys,json,ast,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_integral as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
D=A.openDocument(str(R/'revision_integral_v7/candidate/Ball_v7.FCStd'));p=b.P(D.Params);g=b.xt60_geom(p);xm=g['x0']+p.xt60_fit+p.xt60_width/2;yt=g['y0']+p.xt60_fit+p.xt60_thickness/2;sh={'frame':D.PendulumFrame.Shape.copy()};pairs=[];meta={};V=A.Vector
for yoff in(14.,15.,16.,17.,18.):
 for h in(2.5,2.75,3.,3.1,3.2,3.3,3.5):
  st=V(p.battery_x,yt+yoff,h);en=V(xm,yt,h);mid=(st+en)/2;rad=(en-st).Length/2;s0=V(st.x,st.y,p.battery_z0+p.battery_length);e0=V(en.x,en.y,g['zr']+8);path=Part.Wire([Part.makeLine(s0,st),Part.Arc(st,mid+V(0,0,rad),en).toShape(),Part.makeLine(en,e0)]);name=str(yoff)+'_'+str(h);q=path.makePipeShell([Part.Wire([Part.makeCircle(3.,s0,V(0,0,1))])],True,False);sh[name]=q;pairs.append((name,'frame'));meta[name]={'height':h,'yoffset':yoff,'length':path.Length,'radius':rad}
rr=check_pairs(sh,pairs,workers=2);rows=[{'route':a,**meta[a],'volume':v.volume}for(a,_),v in zip(pairs,rr)];(O/'wire_search.json').write_text(json.dumps(rows,indent=2));print('PASS',[r for r in rows if r['volume']<.001],flush=True)
