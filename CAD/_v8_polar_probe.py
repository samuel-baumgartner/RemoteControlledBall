from pathlib import Path
import math
import FreeCAD as App
import Part
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
solid=bg.arm_turning_solid(p);coins=d.GCoins.Shape
print('TURNING_INPUT','coins',coins.Volume,'covered',solid.common(coins).Volume,'missing',coins.cut(solid).Volume,'case_missing',d.BatteryCase.Shape.cut(solid).Volume,flush=True)
for y in [35,36,39,42,45,50,55]:
 pts,origin=bg.arm_band_section(solid,y-.1,y+.1)
 print('SECTION',y,'points',len(pts),'origin',origin,'maxr',max(math.hypot(x,z) for x,z in pts),flush=True)
 faces=bg.polar_sweep_faces(pts,origin,math.radians(91.5),math.radians(91.5),p.swing_gap)
 env=bg.fuse([f.extrude(App.Vector(0,1,0)) for f in faces])
 for x,z,y0,y1 in bg.arm_coin_tubes(p):
  sample=Part.makeCylinder(p.arm_coin_diameter/2,.5,App.Vector(x,y,z),App.Vector(0,1,0));sample=bg.ry(sample,90);sample.translate(App.Vector(0,-y,0))
  print('SLICE_MISS',y,x,sample.cut(env).Volume,flush=True)
pts=[(33.225+11.375*math.cos(a*math.pi/180),-33+11.375*math.sin(a*math.pi/180)) for a in range(360)]
faces=bg.polar_sweep_faces(pts,False,math.radians(91.5),math.radians(91.5),.5)
env=bg.fuse([f.extrude(App.Vector(0,1,0)) for f in faces]);circle=Part.makeCylinder(9.575,.5,App.Vector(33.225,0,-33),App.Vector(0,1,0));circle=bg.ry(circle,90)
print('ANALYTIC_CIRCLE_MISS',circle.cut(env).Volume,flush=True)
