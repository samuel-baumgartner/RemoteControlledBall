"""Pack motor / battery / coin stacks into the region that can swing >= theta (from obsmap.py) for maximum first
moment S = sum(m * depth) about the swing axis.  Mirror-symmetric in x."""
import itertools, os, sys
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIM, H = 96.0, 1.0
D = np.load(os.path.join(ROOT, "_obs", "map.npz"))
M = D["M"]
N = M.shape[0]
AX = -LIM + np.arange(N)

COIN_R, COIN_T, COIN_M = 15.725, 2.35, 13.2
WALL = 1.2
MOTOR = (46.3, 43.0, 46.3)
MOTOR_M = 0.280
BATT = (79.0, 21.5, 34.0)
BATT_M = 0.080


def sat(R):
    S = np.zeros((N + 1,) * 3, np.int32)
    S[1:, 1:, 1:] = R.astype(np.int32).cumsum(0).cumsum(1).cumsum(2)
    return S


def box_ok(S, c, dims):
    lo = np.rint(np.array(c) - np.array(dims) / 2 + LIM).astype(int)
    hi = np.rint(np.array(c) + np.array(dims) / 2 + LIM).astype(int)
    if (lo < 0).any() or (hi > N).any():
        return False
    a, b, cc = lo
    x, y, z = hi
    v = S[x, y, z] - S[a, y, z] - S[x, b, z] - S[x, y, cc] + S[a, b, z] + S[a, y, cc] + S[x, b, cc] - S[a, b, cc]
    return v == (x - a) * (y - b) * (z - cc)


def box_mask(c, dims, grow=0.0):
    lo = np.rint(np.array(c) - np.array(dims) / 2 - grow + LIM).astype(int).clip(0, N)
    hi = np.rint(np.array(c) + np.array(dims) / 2 + grow + LIM).astype(int).clip(0, N)
    m = np.zeros((N,) * 3, bool)
    m[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] = True
    return m


def best_box(R, dims_list, mass, sym=True, top=1):
    """Best x=0 (sym) placement of a box (any of dims_list) inside R: max depth."""
    S = sat(R)
    res = []
    for dims in dims_list:
        for y in AX:
            for z in AX[AX < 0]:
                if box_ok(S, (0.0, y, z), dims):
                    res.append((-z * mass, (0.0, y, z), dims))
    res.sort(key=lambda r: -r[0])
    return res[:top]


def disc(r, axis):
    k = int(np.ceil(r))
    g = np.arange(-k, k + 1)
    A, B = np.meshgrid(g, g, indexing="ij")
    d = A ** 2 + B ** 2 <= r ** 2
    if axis == "y":
        return d[:, None, :]
    if axis == "x":
        return d[None, :, :]
    return d[:, :, None]


def fill_coins(A, nmin=2, rp=COIN_R + 0.3 + WALL):
    """Greedy deepest-first coin stacks.  'y' stacks (coin faces normal to y) are mirrored in x, 'x' stacks are
    centred on x = 0.  Pocket radius rp includes clearance and wall."""
    stacks, S = [], 0.0
    A = A.copy()
    c0 = N // 2
    Zrow = AX[None, :]
    while True:
        cand = []
        Ey = ndimage.binary_erosion(A, disc(rp, "y"))
        Ey &= Ey[::-1]                                   # mirror partner must fit too
        Ey[(np.abs(AX) > 0.5) & (np.abs(AX) < rp)] = False
        Ey[:, :, AX > -8] = False
        run = np.zeros((N, N, N), np.int16)              # run ending at y index (axes x, y, z)
        run[:, 0] = Ey[:, 0]
        for j in range(1, N):
            run[:, j] = (run[:, j - 1] + 1) * Ey[:, j]
        n = np.floor((run - 2 * WALL) / COIN_T).astype(int)
        n[n < nmin] = 0
        sc = (n > 0) * (np.maximum(-AX, 0)[None, None, :] + 0.01 * n + 0.001)
        i = np.unravel_index(np.argmax(sc), sc.shape)
        if sc[i] > 0:
            cand.append((sc[i], "y", i, int(run[i]), int(n[i])))
        Ex = ndimage.binary_erosion(A, disc(rp, "x"))
        Ex[:, :, AX > -8] = False
        right = np.cumprod(Ex[c0:], axis=0).sum(0)
        left = np.cumprod(Ex[c0::-1], axis=0).sum(0)
        L = 2 * np.minimum(left, right) - 1
        nx = np.floor((L - 2 * WALL) / COIN_T).astype(int)
        nx[nx < nmin] = 0
        scx = (nx > 0) * (np.maximum(-Zrow, 0) + 0.01 * nx + 0.001)
        j = np.unravel_index(np.argmax(scx), scx.shape)
        if scx[j] > 0:
            cand.append((scx[j], "x", (c0,) + j, int(L[j]), int(nx[j])))
        if not cand:
            break
        s, ax, i, L, cnt = max(cand, key=lambda c: c[0])
        c = AX[np.array(i)].astype(float)
        if ax == "y":
            c[1] -= (L - 1) / 2
        placed = [c] + ([c * np.array([-1, 1, 1])] if ax == "y" and abs(c[0]) > 0.5 else [])
        for p in placed:
            stacks.append((ax, p, cnt))
            S += cnt * COIN_M * (-p[2]) / 1000
            A &= ~cyl_mask(p, ax, rp, cnt * COIN_T + 2 * WALL)
    return stacks, S


def cyl_mask(c, ax, r, L):
    X, Y, Z = np.meshgrid(AX, AX, AX, indexing="ij", sparse=True)
    P = {"x": X - c[0], "y": Y - c[1], "z": Z - c[2]}
    a = P[ax]
    o = [P[q] for q in "xyz" if q != ax]
    return (o[0] ** 2 + o[1] ** 2 <= r ** 2) & (np.abs(a) <= L / 2)


def perms(d):
    return sorted(set(itertools.permutations(d)))


M_FIXED = 1.72 - MOTOR_M - BATT_M - 0.015   # ball without WS motor, battery, XT60, arm
ARM_PRINT = (0.040, 25.0)                    # kg, depth mm


def lean(S_m, S_r, th):
    t = np.radians(th)
    return np.degrees(np.arctan2(S_m * np.sin(t), S_r + S_m * np.cos(t)))


def evaluate(label, th, S_items, m_items, coins, S_r_fixed, ncoins=(0, 10, 20, 30, 40, 60, 80)):
    """coins: list of (depth) per coin, deepest first."""
    out = []
    for n in ncoins:
        if n > len(coins):
            break
        S_m = S_items + ARM_PRINT[0] * ARM_PRINT[1] + COIN_M / 1000 * sum(coins[:n])
        Mt = M_FIXED + MOTOR_M + BATT_M + 0.015 + ARM_PRINT[0] + n * COIN_M / 1000
        d0 = (S_m + S_r_fixed) / Mt
        out.append((n, S_m, Mt, d0, lean(S_m, S_r_fixed, th)))
    return out


if __name__ == "__main__":
    th = float(sys.argv[1]) if len(sys.argv) > 1 else 85
    which = sys.argv[2] if len(sys.argv) > 2 else "all"
    R = M >= th
    print("theta", th, "region voxels", R.sum())
    BATT_TOP = -BATT_M * 20.0                # battery + XT60 fixed above the arm (z ~ +20)
    concepts = {"coins": (False, False), "batt": (False, True), "motor": (True, False), "motorbatt": (True, True)}
    for label, (motor, batt) in concepts.items():
        if which != "all" and which != label:
            continue
        variants = [None]
        if motor:
            variants = best_box(R, perms(MOTOR), MOTOR_M, top=4000)
            seen, v2 = [], []
            for v in variants:
                if all(abs(v[1][1] - s[1][1]) + abs(v[1][2] - s[1][2]) > 6 or v[2] != s[2] for s in seen):
                    seen.append(v); v2.append(v)
                if len(v2) >= 6:
                    break
            variants = v2
            if not variants:
                print(label, "motor does not fit"); continue
        best = None
        for mv in variants:
            A = R.copy()
            S_items, items = 0.0, []
            if mv:
                S_items += mv[0]; items.append(("motor", mv[1], mv[2]))
                A &= ~box_mask(mv[1], mv[2], WALL)
            if batt:
                r = best_box(A, perms(BATT), BATT_M)
                if not r:
                    continue
                s, c, dims = r[0]
                S_items += s; items.append(("batt", c, dims))
                A &= ~box_mask(c, dims, WALL)
            st, _ = fill_coins(A)
            coins = sorted([-s[1][2] for s in st for _ in range(s[2])], reverse=True)
            S_r = 0.0 if batt else BATT_TOP
            ev = evaluate(label, th, S_items, 0, coins, S_r)
            key = ev[min(3, len(ev) - 1)][3]
            if best is None or key > best[0]:
                best = (key, items, st, ev)
        if best is None:
            print(label, "nothing fits"); continue
        _, items, st, ev = best
        print(f"== {label} (theta {th}) ==")
        for it in items:
            print("   ", it[0], np.round(it[1], 1), it[2])
        for s in st:
            print("    coins", s[0], np.round(s[1], 1), s[2])
        for n, S_m, Mt, d0, ph in ev:
            print(f"    {n:3d} coins: S_m {S_m:5.2f}  M {Mt:4.2f} kg  depth {d0:5.2f} mm  lean {ph:5.1f}")
