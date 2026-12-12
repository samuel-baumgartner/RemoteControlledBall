"""Bounded scratch subtraction at two verified moving collision sites."""
from native_scope import FIT, MODEL
from current import WORK, digest, write
from motion import Case, apply, exact
from geometry_check import Part, bounds, common, scalar_box, volume


def trial(keys,stock_name):
    c = Case(keys[0])
    stock_index = c.names.index(stock_name)
    stock = c.obj[stock_index]
    data = {"stock_body":stock_name,"stock_volume_mm3":volume(stock),"pairs":{}}
    cutters = []
    for key in keys:
        case = Case(key)
        # The baseline common is already in the coordinate frame with the
        # selected stock stationary. Verify equivalence against the new lift.
        assert not case.moves[case.names.index(stock_name)]
        witness,inter,_ = case.at(case.short)
        assert inter is not None
        cutters.append(scalar_box(*bounds(inter),.3))
        data["pairs"][key] = {"witness_joint_deg":case.short, "baseline":witness}
    tool = Part.makeCompound(cutters)
    cut = stock.cut(tool).removeSplitter()
    assert cut.isValid() and cut.isClosed()
    removed = common(stock,tool)
    accounting = abs(volume(stock)-volume(cut)-volume(removed))
    data.update({"removed_mm3":volume(removed),"removed_bounds_mm":bounds(removed),
                 "result_solid_count":len(cut.Solids),
                 "removed_volume_accounting_residual_mm3":accounting,
                 "cutters_bounds_mm":[bounds(t) for t in cutters]})
    for key in keys:
        case = Case(key)
        i = 1-case.names.index(stock_name)
        q = case.short
        test = apply(case.obj[i],case.moves[i],q)
        target,_ ,_ = exact(cut,test,.08)
        duplicates = {}
        for axis,active in enumerate(case.active):
            if active:
                for delta in (-5.,5.):
                    near = tuple(a + (delta if j==axis else 0) for j,a in enumerate(q))
                    posed = apply(case.obj[i],case.moves[i],near)
                    r,_,_ = exact(cut,posed,.08)
                    duplicates[f"{axis}:{delta:g}"] = {"joint_deg":near,**r}
        before_home,_,_ = case.at((0.,0.,0.))
        after_home,_,_ = exact(cut,case.obj[i],.08)
        assert "overlap_mm3" not in before_home and "overlap_mm3" not in after_home
        data["pairs"][key].update({"target_after_relief":target,
              "negative_control_neutral_before":before_home,"negative_control_neutral_after":after_home,
              "nearby_pose_after_relief":duplicates})
    data["stock_arithmetic_qualified"] = accounting < 1e-4
    return data


if __name__ == "__main__":
    frame = trial(["281:756"],"AxialRightBayFrame")
    retainer = trial(["654:963","768:963"],"InstalledPiece115")
    write(WORK/"relief-trials.json",{"archive_sha256":digest(MODEL),
        "frame":frame,"retainer_and_clip":retainer,
        "disposition":"Local exact screening only. Candidate cutters lack continuous full affected motion and stock/load-path/service qualification. No cut is applied to the delivered file."})
