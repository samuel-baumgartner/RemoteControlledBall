"""Evaluate the pinned nonlinear route at any covered leg fraction."""
import argparse
from pathlib import Path

from context import BASE, RECIPES, SOURCE, digest, read, write
from continuous import correction
from lane_family import Lane, geometry_rows, np

def pose(leg, fraction):
    coverage = read(BASE/"receipts/Mini560-continuous.json")["coverage"]
    knots = read(RECIPES)
    if not 1 <= leg <= len(coverage) or not 0 <= fraction <= 1:
        raise ValueError("Use legs 1–8 and a fraction between 0 and 1.")
    index=leg-1
    a,b=knots[index:index+2]
    p0,p1=(np.array(k["translation_mm"]) for k in (a,b))
    cells=coverage[index]["intervals"]
    cell=next(c for c in cells if c["fraction"][0]<=fraction<=c["fraction"][1] and c["lower_mm"]>0)
    xyz=(1-fraction)*p0+fraction*p1
    values={}
    for side, info in geometry_rows(SOURCE):
        lane=Lane(SOURCE,side,info)
        ka,kb=(np.array(k["lanes"][side]["controls"]) for k in (a,b))
        if fraction in (0,1):
            c=ka if fraction==0 else kb
        else:
            c,_,_,_,_=correction(lane,ka,kb,p0,p1,fraction,fraction)
        length,runs=lane.measure(c,xyz)
        cut=length+info["prefix"][3][2]+info["tray_jacket"]+info["formed"]
        assert abs(length-lane.budget)<1e-7 and min(runs)>0
        values[side]={"cut_mm":cut,"flex_mm":length,"minimum_tangent_run_mm":min(runs),
                      "recipe":lane.recipe(c,xyz)}
    return {"archive_sha256":digest(SOURCE),"recipe_sha256":digest(RECIPES),"guarded_diameter_mm":3.7,
            "leg":leg,"fraction":fraction,"covering_interval":cell,"translation_mm":xyz.tolist(),"lanes":values}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("leg",type=int)
    parser.add_argument("fraction",type=float)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    write(args.destination,pose(args.leg,args.fraction))
