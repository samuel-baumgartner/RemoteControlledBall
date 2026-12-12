"""Independent generous2x3mm-OD lead geometry used by exact CAD audits."""
import math
import FreeCAD as A,Part
V=A.Vector

def make_leads(bg,p):
 g=bg.xt60_geom(p);tail=bg.xt60_model(p).common(bg.box(-100,100,-100,100,g['zr']+.1,g['zr']+8.1)).BoundBox;tx=(tail.XMin+tail.XMax)/2;ty=(tail.YMin+tail.YMax)/2;start=V(p.battery_x,ty+20.,3.);end=V(0,ty,3.);u=end-start;u.normalize();normal=V(-u.y,u.x,0);shapes={};rows={}
 for sg in(-1,1):
  off=normal*(sg*1.75);P0=V(start.x,start.y,p.battery_z0+p.battery_length)+off;S=start+off;E=end+off;P1=V(E.x,E.y,-12.);P2=V(tx,ty+sg*3.5,tail.ZMax);fan=Part.BezierCurve();fan.setPoles([P1,P1+V(0,0,-11.5),P2+V(0,0,11.5),P2]);arch=Part.BezierCurve();arch.setPoles([S,S+V(0,0,8),V(0,ty+15,17)+off,V(0,ty+5,17)+off,E+V(0,0,8),E]);radii=[1/c.curvature(i/400)for c in(arch,fan)for i in range(401)if c.curvature(i/400)>1e-9];path=Part.Wire([Part.makeLine(P0,S),arch.toShape(),Part.makeLine(E,P1),fan.toShape()]);profile=Part.Wire([Part.makeCircle(1.6,P0,V(0,0,1))]);q=path.makePipeShell([profile],True,False);key='batteryLead'+str(sg);shapes[key]=q;rows[key]={'valid':q.isValid(),'solids':len(q.Solids),'centreline_length_mm':path.Length,'minimum_sampled_bend_radius_mm':min(radii),'start_on_battery_short_end_mm':list(P0),'end_on_XT60_terminal_row_mm':list(P2),'envelope_diameter_mm':3.2,'modelled_wire_OD_mm':3.,'volume_mm3':q.Volume,'analytic_pipe_volume_mm3':math.pi*1.6**2*path.Length}
 return shapes,rows
