from pathlib import Path
import FreeCAD as App
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
sweep=d.GArmSweep.Shape
for value in [64.5,66.5,68.5]:
 d.Params.stepdown_d=value
 b=bg.board(p,'stepdown');u0,u1,v0,v1=bg.ends(b);ua=u0-p.board_fit-p.tray_wall;ub=u1+p.board_fit+p.tray_wall
 stand=bg.stepdown_stand(p);cut=stand.cut(sweep).removeSplitter()
 print('SHIFT',value,'stand_pieces',len(cut.Solids),'stand_bounds',cut.BoundBox,flush=True)
 for sign in [-1,1]:
  rail,details=bg.rail_u(p,b,sign,ua,ub,sign<0);rail=bg.placed(rail,b['th']);remain=rail.cut(sweep)
  print('RAIL_RATIO',sign,remain.Volume/rail.Volume,flush=True)
 board=bg.board_box(p,'stepdown')
 outer=bg.Part.makeSphere(p.inner_ball_radius-p.rotation_gap)
 print('BOARD_OUTSIDE_SPHERE',board.cut(outer).Volume,'board_sweep',board.common(sweep).Volume,flush=True)
