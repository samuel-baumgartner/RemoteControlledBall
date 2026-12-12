"""Exact-final-candidate screwfree small-hardware retention and service gates."""
import math
import FreeCAD as App,Part

def run(d,bg,physical,neutral,report,batch,check_pairs):
 p=d.Params;pp=bg.P(p);frame=neutral['PendulumFrame'];report['fixed_hardware_restraint']=[]
 for name in('GBoard_cnc','GBoard_steck','Battery','GXT60','GSwitchA','GSwitchB','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):
  if name.startswith('GBoard_'):rotation=bg.rot(bg.board(pp,'cnc'if name=='GBoard_cnc'else'steck')['th']).Rotation
  else:rotation=App.Rotation()
  blockers=['PendulumFrame']
  if name=='GXT60':blockers.append('GXT60Gate')
  elif name=='GXT60Gate':blockers.append('GXT60')
  elif name.startswith('GSwitchKeeper'):blockers.append('GSwitch'+name[-1])
  elif name.startswith('GSwitch'):blockers.append('GSwitchKeeper'+name[-1])
  for axis in range(3):
   for sign in(-1,1):
    delta=[0,0,0];delta[axis]=sign*.8;shape=neutral[name].copy();shape.translate(rotation.multVec(App.Vector(*delta)))
    pairs=[('part',n)for n in blockers];rows=check_pairs({'part':shape,**{n:neutral[n]for n in blockers}},pairs,workers=2);total=sum(x.volume for x in rows)
    report['fixed_hardware_restraint'].append({'part':name,'local_axis':axis,'sign':sign,'displacement_mm':.8,'required_positive_total':.001,'total_common_mm3':total,'results':[{'pair':pair,'volume_mm3':row.volume,'bounds':row.bounds}for pair,row in zip(pairs,rows)]})
    if total<.001:report['unresolved'].append({'unrestrained_fixed_hardware':name,'axis':axis,'sign':sign})
 # Integral CNC leaf stays connected throughout release, then the board slides
 # out along its actual rail; shell halves are removed for electronics service.
 report['cnc_leaf_release']=[]
 for release in(0,.2625,.525,.7875,1.05):
  shape=frame.cut(bg.sf_cnc_latch_slot(pp)).fuse(bg.sf_cnc_latch(pp,release));row={'release_mm':release,'valid':shape.isValid(),'solids':len(shape.Solids)};report['cnc_leaf_release'].append(row)
  if not row['valid']or row['solids']!=1:report['unresolved'].append({'disconnected_cnc_release':row})
 released=frame.cut(bg.sf_cnc_latch_slot(pp)).fuse(bg.sf_cnc_latch(pp,1.05))
 blockers=physical-{'ShellRightJ','ShellLeftJ','GBoard_cnc','PendulumFrame'}
 for distance in(0,.3,1,2,4,8,16,32,64,80):
  shape=neutral['GBoard_cnc'].copy();shape.translate(App.Vector(-distance,0,0));sh={'board':shape,'frame':released,**{n:neutral[n]for n in blockers}};batch('cnc_released_entry_'+str(distance),sh,[('board',n)for n in sh if n!='board'])
 # Actual1.3mm support-removal tools through both1.6mm CNC gaps open above.
 b=bg.board(pp,'cnc');u0=bg.ends(b)[0];n0,n1=bg.pcb_n(pp,b)
 for x in(u0-3.,u0-pp.board_fit+.8):
  for y in(21.8,23.7):
   tool=Part.makeCylinder(.65,frame.BoundBox.ZMax+5-(n0-14.3),App.Vector(x,y,frame.BoundBox.ZMax+5),App.Vector(0,0,-1));batch('cnc_support_pick_'+str(x)+'_'+str(y),{'tool':tool,'frame':frame},[('tool','frame')])
 # Uncompressed stock switches enter +Y. Keepers are removed; electronics
 # boards are removed before using their exposed central-bay release paddles.
 service=physical-{'ShellRightJ','ShellLeftJ'}-{n for n in physical if n.startswith('GBoard_')}
 for sign,side in[(1,'A'),(-1,'B')]:
  switch='GSwitch'+side;key='GSwitchKeeper'+side
  blockers=service-{switch,key}
  for distance in(0,.2,.5,1,2,3,4,8,16,32):
   shape=neutral[switch].copy();shape.translate(App.Vector(0,distance,0));sh={'switch':shape,**{n:neutral[n]for n in blockers}};batch('unpressed_switch_entry_'+side+str(distance),sh,[('switch',n)for n in blockers])
  for distance in(0,.2,.5,1,2,4,8,16,32):
   shape=bg.sf_switch_keeper(pp,sign,.6);shape.translate(App.Vector(0,distance,0));blockers=service-{key};sh={'key':shape,**{n:neutral[n]for n in blockers}};batch('switch_keeper_release_'+side+str(distance),sh,[('key',n)for n in blockers])
  U,vh,wh=bg.head_dims(pp);point=App.Placement(bg.stop_matrix(pp,sign)).multVec(App.Vector(-U-.6,0,-12));tool=Part.makeCylinder(.65,30,point,App.Vector(-sign,0,-.1));blockers=service-{key};sh={'tool':tool,**{n:neutral[n]for n in blockers}};batch('switch_keeper_tool_'+side,sh,[('tool',n)for n in blockers])
 # The unchanged combined XT60 pair slides from -Y into a stepped open channel.
 # Its gate MUST be removed before either electrical connector half is unplugged.
 blockers=physical-{'ShellRightJ','ShellLeftJ','GXT60','GXT60Gate'}
 for distance in(0,.5,1,2,4,8,16,32,60):
  shape=neutral['GXT60'].copy();shape.translate(App.Vector(0,-distance,0));sh={'xt':shape,**{n:neutral[n]for n in blockers}};batch('xt60_stock_entry_minusY_'+str(distance),sh,[('xt',n)for n in blockers])
 blockers=physical-{'ShellRightJ','ShellLeftJ','GXT60Gate'}
 for slide,lower in[(x,0)for x in(0,.3,.5,1,2,4,6,8,10)]+[(10,x)for x in(2,4,8,16,24,40)]:
  raw=bg.sf_xt60_gate_raw(bg.xt60_geom(pp),pp,.3);raw.translate(App.Vector(0,-slide,-lower));shape=bg._xt60_centered(pp,raw);sh={'gate':shape,**{n:neutral[n]for n in blockers}};batch('xt60_gate_service_'+str(slide)+'_'+str(lower),sh,[('gate',n)for n in blockers])
 # A fullX-axis cylinder enclosing the low connector proves ALL relative shell
 # rotations clear, including joint lugs, rather than testing only neutral.
 report['xt60_all_shell_angles']=[]
 for name in('GXT60','GXT60Gate'):
  bb=neutral[name].BoundBox;radius=math.hypot(max(abs(bb.YMin),abs(bb.YMax)),max(abs(bb.ZMin),abs(bb.ZMax)))+.2
  envelope=Part.makeCylinder(radius,bb.XLength+.4,App.Vector(bb.XMin-.2,0,0),App.Vector(1,0,0));pairs=[('envelope',n)for n in('ShellRightJ','ShellLeftJ')];rows=check_pairs({'envelope':envelope,**{n:neutral[n]for n in('ShellRightJ','ShellLeftJ')}},pairs,workers=2)
  item={'part':name,'conservative_radius_mm':radius,'coverage':'all relative0..360deg shell/carrier rotations','results':[{'shell':pair[1],'volume_mm3':row.volume}for pair,row in zip(pairs,rows)]};report['xt60_all_shell_angles'].append(item)
  if any(row.volume>.001 for row in rows):report['unresolved'].append({'xt60_shell_rotational_envelope':item})
