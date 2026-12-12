"""Bracket the first sampled interference and compare the earlier R2 case."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from collisions import Operands, located, measure
from kinematics import CASES, LINKS, Laws
from stage import INDEPENDENT, OUT, document, write
import Part

THRESHOLD_MM3 = 0.01


def run(scratch):
    native = json.loads((OUT / "native.json").read_text())
    operands = Operands(scratch, native)
    with ZipFile(scratch / "arm-r4-full.sc") as archive:
        laws = Laws(document(archive))
    _, neutral = laws.pose()
    report = {}
    for name, side, command, end in (("left pitch motor", "L", "PitchLInput", 30),
                                     ("right pitch motor", "R", "PitchRInput", 30),
                                     ("left shoulder motor", "L", "SideLInput", -70)):
        case, link = CASES[side], LINKS[side]
        case_r4, link_step = operands.load(case), operands.load(link)
        if case_r4 is None or link_step is None:
            raise RuntimeError(f"Open witness operands: {operands.rejected}")
        prior = Part.read(str(INDEPENDENT / "arm-styling-r2" / "parts" / f"GArm{side}.step"))
        if not prior.isClosed() or not prior.isValid():
            raise RuntimeError(f"The pinned R2 case did not open as a closed solid: {side}")
        points = {}

        def at(fraction):
            if fraction not in points:
                amount = fraction*end
                parameters, moves = laws.pose(changes={command: amount})
                shapes = {case: located(case_r4, neutral(case), moves(case)),
                          link: located(link_step, neutral(link), moves(link))}
                result, = measure(shapes, [(case, link)])
                if isinstance(result, str):
                    raise RuntimeError(result)
                row = {"motor_input_deg": amount, "r4_overlap_mm3": result.volume,
                       "physical_deg": [parameters(f"{joint}_{side.lower()}")
                                        for joint in ("arm_angle", "elbow_pitch", "elbow_fold")],
                       "intersection_bounds_mm": result.bounds}
                if fraction == 1:
                    shapes[case] = located(prior, (), moves(case))
                    previous, = measure(shapes, [(case, link)])
                    if isinstance(previous, str):
                        raise RuntimeError(previous)
                    row["r2_overlap_mm3"] = previous.volume
                points[fraction] = row
            return points[fraction]

        first = None
        for i in range(11):
            if at(i/10)["r4_overlap_mm3"] >= THRESHOLD_MM3:
                first = i
                break
        bracket = None
        if first is not None and first > 0:
            lo, hi = (first-1)/10, first/10
            while abs(end)*(hi-lo) > 0.1:
                mid = (lo+hi)/2
                if at(mid)["r4_overlap_mm3"] >= THRESHOLD_MM3:
                    hi = mid
                else:
                    lo = mid
            bracket = {"below_threshold": at(lo), "at_or_above_threshold": at(hi)}
        report[name] = {"command": command, "pair": [case, link],
                        "threshold_mm3": THRESHOLD_MM3, "first_sample_bracket": bracket,
                        "endpoint": at(1), "samples": [v for _, v in sorted(points.items())]}
        write(OUT / "witness-edges.json", report)
        print(name, bracket, "endpoint", report[name]["endpoint"], flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
