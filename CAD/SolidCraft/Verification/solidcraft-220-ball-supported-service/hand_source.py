"""Export baseline indexed HandL packet and the exact near-peer inventory."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
BASE = OWN.parent / "solidcraft-220-ball-service-closure"
sys.path.insert(0,str(BASE))
from native_geometry import Session, dump, geometric_gap, inspected, mount_settings, projection, settings
from integrate import WORK, digest, read, write

WINDOW = {"bbox":{"min":[-72.,-25.,-17.],"max":[-45.,46.,77.]}}
FRAME = "ConnectedTrialFrame"
ANCHOR = "HandLAnchorScrew001"


def main(archive):
    stock = read(BASE/"receipts/source-stage-entry-inventory.json")["staged"]
    names = sorted(n for n,row in stock.items() if n!="NominalShellEnvelope" and
                   (n==ANCHOR or geometric_gap(row,WINDOW)<.1))
    scope = projection(archive,"supported-HandL", names, mode="Service with tilted pack")
    folder = WORK/"hand"
    folder.mkdir(exist_ok=True)
    with Session("supported-HandL",source=scope) as sc:
        inspected(sc)
        settings(sc,mount_settings())
        home = dump(sc,names)
        settings(sc,{"HandLAnchorRelease":"1"})
        parked = dump(sc,names)
        assert all(home[n]==parked[n] for n in names if n!=ANCHOR)
        assert abs(parked[ANCHOR]["center_of_mass"][1]-home[ANCHOR]["center_of_mass"][1]-30)<2e-7
        for n,row in home.items():
            if n not in {ANCHOR,"HandLAnchorScrew","InstalledPiece221","InstalledPiece215"}:
                assert max(abs(a-b) for k in ("min","max") for a,b in
                           zip(row["bbox"][k],stock[n]["bbox"][k],strict=True)) < .004, n
            if n != FRAME:
                sc.execute("file.export",path=str(folder/f"{n}.step"),bodies=[n])
        settings(sc,{"HandLAnchorRelease":"0"})
        assert dump(sc,names)==home
    write(WORK/"hand-source.json",{"archive_sha256":digest(archive),
          "index_row":"Service with tilted pack","window":WINDOW,
          "anchor_motion_mm":[0,30,0],"anchor_return":True,
          "home":home,"parked_anchor":parked[ANCHOR],
          "source_inventory_sha256":digest(BASE/"receipts/source-stage-entry-inventory.json")})


if __name__=="__main__":
    main(Path(sys.argv[1]))
