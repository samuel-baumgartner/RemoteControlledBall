"""Actual open support/paddle routes and completed board-order cross checks."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part,MeshPart
import ballgen7_simple as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_simple_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);sh={n:d.getObject(n).Shape.copy()for n in('PendulumFrame','GTrimCassette','GTrimCover','GSideExtR','GSideExtL','GBoard_cnc','GBoard_steck','GBoard_stepdown')};pairs=[];routes=[]
def tool(name,target,start,axis,length,diam=1.3,desc=''):
 sh[name]=Part.makeCylinder(diam/2,length,V(*start),V(*axis));pairs.append((name,target));routes.append({'name':name,'target':target,'start_world_mm':start,'axis':axis,'length_mm':length,'diameter_mm':diam,'purpose':desc})
xc=b.trim_center(p)
tool('track_underside','PendulumFrame',[-110,10,-53.5],[1,0,0],48.75,desc='Open−X extraction below first printed male T-track section')
end=p.trim_x-16.2-1.1-.25;tool('index_ledge_underside','PendulumFrame',[-110,6.8,-46.2],[1,0,0],end+110,desc='Open−X extraction under exposed indexing ledge')
tool('cassette_T_channel','GTrimCassette',[xc-30,10,-53.5],[1,0,0],60,desc='Through-open7.6×3.6mm T channel, bothXends accessible')
tool('cassette_leaf_gap','GTrimCassette',[xc-13.4,-80,p.trim_z],[0,1,0],120,desc='Actual1.6mm through-open leaf/cup gap,1.3mm pick')
end=p.trim_y0+p.trim_coin_count*p.trim_coin_thickness+.6-.25;tool('cassette_coin_bore','GTrimCassette',[xc,-80,p.trim_z],[0,1,0],end+80,desc='Full21.65mm mouth, supports cleaned before coin loading')
for sign in(-1,1):tool('cover_hook_'+str(sign),'GTrimCover',[xc,p.trim_y0+14.8,p.trim_z],[sign,0,0],12.,desc='Loose cover exterior under-hook support accessible from open center')
for sign,side in((1,'R'),(-1,'L')):
 end=b.arm_x(p)[4];tool('extension_split_'+side,'GSideExt'+side,[sign*(end+30),0,0],[-sign,0,0],38.5,desc='Bed-facing1.6mm split open through to near fixed root')
for name,g in b.winder_records(p).items():
 z=g['z1']-min(p.winder_flare,.8)-p.winder_lip-.9;r=p.winder_radius+min(p.winder_flare,.8)+.1;ym=sum(g['ys'])/2
 signs=(-1,1)if name=='Main'else(1 if name=='R'else -1,)
 for sign in signs:
  start=110*sign;end=g['x']+sign*r;tool('winder_'+name+'_side'+str(sign),'PendulumFrame',[start,ym,z],[-sign,0,0],abs(start-end),desc='Exposed stadium lip support approached horizontally below flare')
 if name!='Main':
  for sign,y in((-1,g['ys'][0]-r),(1,g['ys'][1]+r)):
   start=100*sign;tool('winder_'+name+'_end'+str(sign),'PendulumFrame',[g['x'],start,z],[0,-sign,0],abs(start-y),desc='Exposed bobbin end supports open before hardware')
tool('cassette_index_tooth','GTrimCassette',[xc-16.2,100,-46.45],[0,-1,0],93.4,desc='Exposed detent-tooth first-layer support approached from+Y with cassette loose')
# Recheck the original CNC root and exposed ESP leaf support faces on newFrame.
bb=b.board(p,'cnc');u0,u1,v0,v1=b.ends(bb);n0,n1=b.pcb_n(p,bb)
key='CNC_root';sh[key]=b.placed(Part.makeCylinder(.65,18,V(u0-3.5,v1-6,n0-15.1),V(0,1,0)),bb['th']);pairs.append((key,'PendulumFrame'));routes.append({'name':key,'target':'PendulumFrame','diameter_mm':1.3,'purpose':'Unchanged CNC root exposed−X underside'})
bb,uc,hw,v0,v1,n0,n1,web=b.sf_esp_geom(p);u=uc+hw+p.board_fit;root=v1-14.5
for i,v in enumerate((root+3,v1-10,v1-5,v1-1)):
 key='ESP_front'+str(i);sh[key]=b.placed(Part.makeCylinder(.65,n1+8-(n0+n1)/2,V(u-.8,v,n1+8),V(0,0,-1)),bb['th']);pairs.append((key,'PendulumFrame'));routes.append({'name':key,'target':'PendulumFrame','diameter_mm':1.3,'purpose':'Exposed component-facing leaf underside below first printedXlayer'})
key='ESP_barb';sh[key]=b.placed(Part.makeCylinder(.65,14,V(uc+hw-1.4,v1-2,(n0+n1)/2),V(0,1,0)),bb['th']);pairs.append((key,'PendulumFrame'));routes.append({'name':key,'target':'PendulumFrame','diameter_mm':1.3,'purpose':'ESP barb cleanup from open upper side'})
rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];report={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'routes':routes,'support_rows':rows,'support_hits':[q for q in rows if q['volume']>.001]}
# Boards may be installed ESP,Stepdown,CNC; each stock path also clears the other boards.
ss={n:sh[n]for n in('GBoard_cnc','GBoard_steck','GBoard_stepdown')};pairs=[]
for stock,axis in [('GBoard_cnc',V(-1,0,0)),('GBoard_steck',b.rot(b.board(p,'steck')['th']).Rotation.multVec(V(0,1,0)))]:
 for dist in(0.,.3,1.,2.,4.,8.,16.,32.,64.,80.):
  key=stock+str(dist);ss[key]=sh[stock].copy();ss[key].translate(axis*dist)
  for other in('GBoard_cnc','GBoard_steck','GBoard_stepdown'):
   if other!=stock:pairs.append((key,other))
rr=check_pairs(ss,pairs,workers=2);report['board_cross_rows']=[{'a':a,'b':bb,'volume':v.volume}for(a,bb),v in zip(pairs,rr)];report['board_cross_hits']=[q for q in report['board_cross_rows']if q['volume']>.001]
# Record exact native-to-bedFrame transform used to map the actual layer findings.
s=sh['PendulumFrame'].copy();s.Placement=A.Placement(V(),A.Rotation(V(0,1,0),-90)).multiply(s.Placement);mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.2,Relative=False);report['frame_bed_transform']={'rotation_axis':[0,1,0],'rotation_deg':-90.,'mesh_bed_shift_z_mm':-mesh.BoundBox.ZMin,'mapping':'printX=-worldZ;printY=worldY;printZ=worldX+bedshift'}
report['ready']=not report['support_hits']and not report['board_cross_hits'];(O/'v7_support_tools.json').write_text(json.dumps(report,indent=2));print('SUPPORT/CROSS READY',report['ready'],'HITS',report['support_hits'],report['board_cross_hits'],flush=True)
