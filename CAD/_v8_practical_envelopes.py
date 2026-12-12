"""Continuous required-range WS enclosures with complete native coverage proof."""
import math,hashlib
import FreeCAD as A,Part
V=A.Vector

def make_envelopes(b,p,ss):
    tools=list(b.sf_simple_swing_tools(p));roof=b.integral_ws_top_latches(p);assert not roof.isNull(), 'actual roof construction null'
    boxes=[]
    for name,q in tools:
        bb=q.BoundBox;boxes.append((name,b.box(bb.XMin+.8,bb.XMax-.8,bb.YMin+.7,bb.YMax-.7,bb.ZMin+.8,bb.ZMax-.8)))
    subjects={n:ss[n].copy()for n in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL')}
    g=b.ws_geom(p)
    subjects['WSMotor']=subjects['WSMotor'].fuse(Part.makeCylinder(2.5,p.ws_shaft_length,V(0,g['yf'],-g['d']),V(0,1,0)))
    subjects['WSGearPrint']=Part.makeCylinder(p.ws_module*(p.ws_gear_teeth/2+1),p.ws_gear_width+p.ws_hub_length,V(0,g['gy0'],-g['d']),V(0,1,0))
    coverage={};roof_residuals=[]
    for n,q in subjects.items():
        initial=q.Volume;remaining=q.copy()
        for name,box in boxes:
            if remaining.Volume<1e-7:break
            a,c=remaining.BoundBox,box.BoundBox
            if a.XMax<c.XMin or c.XMax<a.XMin or a.YMax<c.YMin or c.YMax<a.YMin or a.ZMax<c.ZMin or c.ZMax<a.ZMin:continue
            covered=remaining.common(box,1e-8).Volume
            if abs(remaining.Volume-covered)<1e-7:
                remaining=Part.Shape();break
            remaining=remaining.cut(box,1e-8)
        # OCC may raise Null shape when subtracting the two exactly coincident
        # remaining roof hooks. Intersect each disjoint roof solid independently;
        # their exact common volumes sum to the complete covered material.
        roof_common=sum(remaining.common(sol,1e-8).Volume for sol in roof.Solids)if remaining.Volume>1e-7 else 0.
        if remaining.Volume>1e-7:roof_residuals.append(remaining.copy())
        v=remaining.Volume-roof_common;coverage[n]={'original_mm3':initial,'after_nominal_boxes_mm3':remaining.Volume,'covered_by_disjoint_actual_roof_solids_mm3':roof_common,'outside_all_nominal_boxes_and_roof_mm3':v,'remaining_valid_or_empty':remaining.isNull()or remaining.isValid(),'roof_solid_count':len(roof.Solids)}
        assert math.isfinite(v)and-1e-6<=v<=1e-5,(n,v)
    angles=b.sf_simple_swing_angles(p,tools);radius=max(math.hypot(max(abs(q.BoundBox.XMin),abs(q.BoundBox.XMax)),max(abs(q.BoundBox.ZMin),abs(q.BoundBox.ZMax)))for _,q in boxes)
    step=max(abs(c-a)for a,c in zip(angles,angles[1:]));bound=2*radius*math.sin(math.radians(step)/4);assert bound<.8
    result={}
    for name,q in boxes:
        bb=q.BoundBox;points=[]
        # Additional0.8mm square padding encloses a0.8mm circle around every
        # nominal point. Nearest-sample displacement is strictly smaller.
        for angle in angles:
            c=math.cos(math.radians(angle));sn=math.sin(math.radians(angle))
            for x in(bb.XMin-.8,bb.XMax+.8):
                for z in(bb.ZMin-.8,bb.ZMax+.8):points.append((x*c-z*sn,x*sn+z*c))
        poly=b.sf_planar_convex_hull(points);points3=[V(x,bb.YMin-.7,z)for x,z in poly];shape=Part.Face(Part.makePolygon(points3+[points3[0]])).extrude(V(0,bb.YLength+1.4,0));assert shape.isValid()and len(shape.Solids)==1;result['WSContinuous_'+name]=shape
    extra_roof=Part.makeCompound(roof_residuals)if roof_residuals else Part.Shape();assert not extra_roof.isNull(),'Expected actual rear hooks outside bare original boxes';bb=extra_roof.BoundBox;outer=Part.makeCylinder(25.5,bb.YLength+.02,V(0,bb.YMin-.01,0),V(0,1,0));inner=Part.makeCylinder(13.5,bb.YLength+.2,V(0,bb.YMin-.1,0),V(0,1,0));annulus=outer.cut(inner);roof_missing=extra_roof.Volume-extra_roof.common(annulus,1e-8).Volume;assert-1e-6<=roof_missing<=1e-5;result['WSContinuous_actual_roof_annulus']=annulus
    return result,{'additional_roof_residual_bounds':str(extra_roof.BoundBox),'additional_roof_residual_volume_mm3':extra_roof.Volume,'roof_actual_outside_annulus_mm3':roof_missing,'complete_native_nominal_coverage':coverage,'required_range_deg':[-90.,90.],'enclosed_range_deg':[min(angles),max(angles)],'angle_count_pure_2D_math':len(angles),'max_step_deg':step,'nearest_sample_displacement_bound_mm':bound,'additional_XZ_padding_mm':.8,'method':'Each actual nominal solid is contained in the recorded union of bare boxes and the actual roof leaves. Existing0.8mm padding bounds every intermediate required carrier angle. Full-round shaft and pinion occupancy includes every retained internal51:15 phase. These are math hulls, not repeated CAD recomputes.'}
