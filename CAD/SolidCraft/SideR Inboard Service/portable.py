"""Apply the additive web, then shaft corridor to an evaluated keeper-relieved right frame."""
from pathlib import Path
import json
import sys

from explore import Part, WORK
from web import record, common

OWN=Path(__file__).resolve().parent


def apply(src,target):
    stock=Part.read(str(src))
    web=Part.read(str(OWN/"inboard-web.step"))
    tool=Part.read(str(OWN/"inboard-cutter.step"))
    assert not stock.isNull() and stock.isValid() and len(stock.Solids)==1, src
    joined=stock.fuse(web).removeSplitter()
    result=joined.cut(tool).removeSplitter()
    assert result.isValid() and len(result.Solids)==1
    assert not target.exists()
    result.exportBrep(str(target))
    return {"before":record(stock),"after":record(result),
            "added_mm3":joined.Volume-stock.Volume,"removed_mm3":joined.Volume-result.Volume}


if __name__=="__main__":
    p,q=map(Path,sys.argv[1:])
    output=apply(p,q)
    print(json.dumps(output))
