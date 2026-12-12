"""Test the smallest simple housing-pocket hypothesis without editing the archive."""
from pathlib import Path
import sys
from focused_occt import Operands, Part, V, bounds, moved, pair, volume
from integrate import digest, write

PAIRS=(("SwitchPlunger","InstalledPiece221","InstalledPiece222"),
       ("SwitchPlunger001","InstalledPiece215","InstalledPiece223"))


def trial(src,dest):
    operands=Operands(src)
    result={"archive_sha256":digest(src),
            "scope":"Hypothetical purchased-switch internal guide pocket. Original hull stays in the checkpoint because no internal guide dimensions or physical load data are available.",
            "pairs":{}}
    for p,h,k in PAIRS:
        plunger,housing,keeper=[operands[n] for n in (p,h,k)]
        lo,hi=bounds(plunger)
        x,y=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2
        assert abs(hi[0]-lo[0]-3.3)<4e-6 and abs(hi[1]-lo[1]-3.3)<4e-6
        tool=Part.makeCylinder(1.67,hi[2]-lo[2]+.43,V(x,y,lo[2]-.02))
        # Bind the cylindrical cover to actual plunger solids. A translation
        # stays inside the same cylinder from the first to the last station.
        assert volume(plunger.cut(tool))<2e-8
        assert volume(moved(plunger,(0,0,.39)).cut(tool))<2e-8
        cut=housing.cut(tool).removeSplitter()
        assert cut.isValid() and len(cut.Solids)==1
        reaction=pair(cut,keeper)
        result["pairs"][p]={"stock_housing":h,"stock_keeper":k,
           "test_pocket_axis_origin_mm":[x,y,lo[2]-.02],"test_pocket_radius_mm":1.67,
           "removed_housing_volume_mm3":housing.Volume-cut.Volume,
           "keeper_reactions":[pair(housing,keeper),reaction],
           "guarded_motion":"The complete straight plunger locus is contained by the finite cylinder. This tests geometry of a trial guide recess only.",
           "stock_endpoint":pair(moved(plunger,(0,0,.39)),housing),
           "hypothesis_endpoint":pair(moved(plunger,(0,0,.39)),cut)}
        write(dest,result)


if __name__=="__main__":
    trial(*(Path(s) for s in sys.argv[1:]))
