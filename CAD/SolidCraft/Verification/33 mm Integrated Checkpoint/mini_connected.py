"""Test whether remaining connected chords can reach the supported G endpoint."""
from collections import defaultdict
from math import dist
from pathlib import Path
import sys

from focused_occt import Operands, moved, pair
from integrate import MINI, digest, doc, read, write

STEPS=(0.,6.,12.,20.,30.,40.,60.,80.)
DOCK="V78XT60MountedDock"
MALE="V78XT60Male"


def evaluate(model,dest):
    # Native G keeps the retained male and dock at their base stations.
    route=read(MINI/"continuous-replay.json")
    alternate=read(MINI/"male-release-trial.json")
    data={lane:r for lane,r in route["wire_route"].items()}
    source={f["name"]:f for f in doc(model)["features"]}
    starts={lane:source[f"Converter {lane} section 01"] for lane in data}
    start=starts["A"]["axis"]
    travel20=tuple(-20*x for x in start)
    geo=Operands(model)
    male,dock=geo[MALE],geo[DOCK]
    legs=(
        ("fixed male",(0.,0.,0.)),
        ("keyed male 20 mm",travel20),
        ("keyed male then -Z6",(travel20[0],travel20[1],travel20[2]-6)),
        ("keyed male then +Z0.3", (travel20[0],travel20[1],travel20[2]+.3)),
        ("keyed male then -X0.3", (travel20[0]-.3,travel20[1],travel20[2])),
        ("additional keyed +5 mm",tuple(x*1.25 for x in travel20)),
        ("additional keyed +15 mm",tuple(x*1.75 for x in travel20)),
        ("keyed 25 mm and positive Z6",tuple(x*1.25+(6. if i==2 else 0.) for i,x in enumerate(travel20))),
        ("keyed 35 mm and positive Z20",tuple(x*1.75+(20. if i==2 else 0.) for i,x in enumerate(travel20))),
        ("keyed male then -Z20",(travel20[0],travel20[1],travel20[2]-20)),
    )
    result={"archive_sha256":digest(model),
      "scope":"Exact housing endpoint tests and a necessary unconstrained wire-length condition for the landed pad route. No chord test demonstrates a viable R8 path.",
      "keyed_direction":start,
      "upstream_receipt_sha256":digest(MINI/"male-release-trial.json"),
      "first_bend_release_need_mm":{lane:r["first_bend_fixed_shortfall_mm"] for lane,r in
                                    alternate["moved_male_stationary_guide_bounds"].items()},
      "results":[]}
    for label,delta in legs:
        row={"housing_pose":label,"translation_mm":delta,"housing_dock":pair(moved(male,delta),dock),"lanes":{}}
        for lane,r in data.items():
            source=tuple(x+y for x,y in zip(starts[lane]["base"],delta,strict=True))
            tests=[]
            for height in STEPS:
                pad=[r["pad_mm"][0],r["pad_mm"][1]+(2.2 if height>=6 else 0.),r["pad_mm"][2]+height]
                minimum=dist(source,pad)
                tests.append({"lift_mm":height,"minimum_length_mm":minimum,
                   "shortfall_mm":minimum-r["nominal_male_to_pad_mm"]})
            row["lanes"][lane]=tests
        result["results"].append(row)
        write(dest,result)


if __name__=="__main__":
    evaluate(*(Path(s) for s in sys.argv[1:]))
