"""Slide-room map for a carriage that moves along x: for every (y, z) the half-length X of the longest x-segment
[-X, X] that stays clear of the fixed parts (meshes in CAD/_obs31) and inside the ball. A carriage whose half-width
along x is a at (y, z) can shift +-(X - a) there."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import obsmap as om
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = {
    "side": ["HolderCylR", "HolderCylL", "SideMotorR", "SideMotorL", "CapR", "CapL", "SpineFlareR", "SpineFlareL", "Spine",
             "HousingSweepR", "HousingSweepL"],
    "shell": ["RingSweep", "GJointSweep"],
    "main": ["MainMotor", "MainHolderBox", "MainGear", "GMainLatchHooks", "GWebMain", "GPinionPass", "MainGearPass"],
    "boards": ["GBoard_cnc", "GFree_cnc", "GBoard_steck", "GFree_steck", "GBoard_stepdown", "GFree_stepdown", "cnc_stand",
               "steck_stand", "esp_mount", "GXT60", "xt60_cradle"],
    "movable": ["stepdown_stand", "winders", "raceways"],
}


def occ_of(names, sub="_obs31"):
    occ = np.zeros((om.N,) * 3, bool)
    for n in names:
        occ |= om.voxelize(om.read_stl(os.path.join(ROOT, sub, n + ".stl")))
    return occ


def xfree(occ, clear=1.0):
    X, Y, Z = np.meshgrid(om.AX, om.AX, om.AX, indexing="ij")
    occ = occ | (X ** 2 + Y ** 2 + Z ** 2 > (om.R_BALL - clear) ** 2)
    i0 = np.argmin(np.abs(om.AX))
    # distance from x=0 to the first occupied voxel on each side
    pos = occ[i0:, :, :]
    neg = occ[i0::-1, :, :]
    fp = np.where(pos.any(0), pos.argmax(0), pos.shape[0]) * om.H
    fn = np.where(neg.any(0), neg.argmax(0), neg.shape[0]) * om.H
    return np.minimum(fp, fn) - om.H / 2


if __name__ == "__main__":
    use = sys.argv[1].split(",") if len(sys.argv) > 1 else list(GROUPS)
    names = sum((GROUPS[k] for k in use), [])
    F = xfree(occ_of(names))
    np.save(os.path.join(ROOT, "_obs31", "xfree_" + "_".join(use) + ".npy"), F)
    fig, ax = plt.subplots(figsize=(9, 9))
    ext = [om.AX[0], om.AX[-1], om.AX[0], om.AX[-1]]
    im = ax.imshow(F.T, origin="lower", extent=ext, cmap="viridis", vmin=0, vmax=60)
    cs = ax.contour(om.AX, om.AX, F.T, levels=[40, 45, 48, 51, 54], colors=["w", "c", "y", "orange", "r"], linewidths=0.8)
    ax.clabel(cs, fmt="%d")
    ax.set_xlabel("y (mm)"); ax.set_ylabel("z (mm)"); ax.set_title("free half-length along x: " + ",".join(use))
    ax.add_patch(plt.Circle((0, 0), 93.5, fill=False, color="k"))
    ax.grid(alpha=0.3)
    plt.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(os.path.join(ROOT, "_obs31", "xfree_" + "_".join(use) + ".png"), dpi=90)
