from apply_motors import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'))
r={'saved_swing':str(d.Motion.swing),'frame_type':d.PendulumFrame.TypeId,'proxy':repr(getattr(d.PendulumFrame,'Proxy',None)),'properties':d.PendulumFrame.PropertiesList}
before=world(d.PendulumFrame);r['saved_case_placement']=str(d.BatteryCase.Placement);d.Motion.swing=0;d.recompute();after=world(d.PendulumFrame)
r['frame_symmetric_volume_change_on_recompute']=[before.cut(after).Volume,after.cut(before).Volume]
r['neutral_case_placement']=str(d.BatteryCase.Placement)
r['neutral_case_frame_intersection_mm3']=world(d.BatteryCase).common(after).Volume
(ROOT/'recompute-guard.json').write_text(json.dumps(r,indent=2));print(r)
