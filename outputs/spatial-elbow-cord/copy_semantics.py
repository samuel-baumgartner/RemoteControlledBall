from build import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows.FCStd'));s=neutral(d.GArmR);before=list(s.Placement.toMatrix().A);b=s.BoundBox
c=s.copy(False);c.Placement=rt(V(),X,17)*A.Placement(V(1,2,3),A.Rotation())
assert list(s.Placement.toMatrix().A)==before
bb=s.BoundBox;assert [bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax]==[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
(ROOT/'copy-sharing.json').write_text(json.dumps({'passed':True,'copyGeom':False,'placement_independent':True,'source_geometry_bounds_unchanged':True}))
