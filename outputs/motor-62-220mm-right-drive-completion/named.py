"""Export independently usable neutral geometry and retained locator hardware."""
from pathlib import Path
import sys

from checkpoint import App, fuses, moved, read_stock, receipt, save, single
from combined import merge
from pitch import Q,Q0
from routes import hex_y,y_cylinder


def main(output):
    ids = ("PitchRPart016","PitchRPart017","PitchRPart020")
    doc, stock = read_stock(set(ids))
    App.closeDocument(doc.Name)
    ground,merge_readback = merge()
    shapes = {"RightBackboneFullDriveTrial":ground}
    for i,z in enumerate((-10.32,10.32),1):
        shapes[f"RightOutputCapM2_{i}"] = single(fuses([
            y_cylinder(-3.25,.01,.825,57.39,z),
            y_cylinder(0.,2.75,1.,57.39,z),
            y_cylinder(2.75,4.75,1.89,57.39,z)]).cut(
                hex_y(1.5,3.55,4.76,57.39,z)), "terminal cap screw")
    shapes.update({n+"Relayed":moved(stock[n],Q-Q0) for n in ids})
    receipt(output,"named",{"reopened":save(output,shapes),"merge":merge_readback})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
