"""Best swing-arm payload layout per swing angle, from the swing maps (see swingmap.py)."""
import itertools, math, sys
import numpy as np
from scipy.ndimage import minimum_filter

G = 2.0
ax = np.arange(-92, 92.1, G)
axz = ax[ax <= 10]


def grid(name):
    d = np.load(f"/tmp/swing_{name}.npy")
    L = np.full((len(ax), len(ax), len(axz)), -1.0)
    ix = np.round((d[:, 0] + 92) / G).astype(int); iy = np.round((d[:, 1] + 92) / G).astype(int); iz = np.round((d[:, 2] + 92) / G).astype(int)
    L[ix, iy, iz] = d[:, 3]
    return L


ITEMS = {  # name: (dims, mass kg, allowed orientations)
    "motor": ((46, 43, 46), 0.29, [(46, 43, 46)]),
    "battery": ((79, 34, 21.5), 0.13, None),
    "coins": ((33, 33, 16), 0.085, None),
}


def placements(L, dims, th, k=400):
    n = [int(math.ceil(s / G)) + 1 for s in dims]
    mf = minimum_filter(L, size=n, mode="constant", cval=-1)
    ok = np.argwhere(mf >= th)
    out = []
    for i, j, l in ok:
        c = np.array([ax[i], ax[j], axz[l]])
        if n[0] % 2 == 0: c[0] -= G / 2
        if n[1] % 2 == 0: c[1] -= G / 2
        if n[2] % 2 == 0: c[2] -= G / 2
        if abs(c[0]) > 1.5: continue
        out.append(c)
    out.sort(key=lambda c: c[2])
    return out[:k]


def overlap(c1, d1, c2, d2):
    return all(abs(c1[i] - c2[i]) < (d1[i] + d2[i]) / 2 for i in range(3))


def solve(name, ws_on_arm=True, coins=True, S_r0=1.9, Y_r0=-14.3, M=1.70):
    L = grid(name)
    names = (["motor"] if ws_on_arm else []) + ["battery"] + (["coins"] if coins else [])
    S_r = S_r0; Y_r = Y_r0 + (0 if ws_on_arm else 16.0)
    res = []
    for th in (30, 40, 45, 50, 55, 60, 70, 80, 90):
        cand = {}
        for nm in names:
            dims, m, ors = ITEMS[nm]
            ors = ors or sorted(set(itertools.permutations(dims)))
            cand[nm] = [(c, o, m) for o in ors for c in placements(L, o, th, 150)]
        best = None
        def rec(i, chosen):
            nonlocal best
            if i == len(names):
                Sm = sum(m * -c[2] for c, o, m in chosen) + 0.05 * 40
                Ym = sum(m * c[1] for c, o, m in chosen)
                Y = Y_r + Ym; S0 = S_r + Sm
                if S0 <= 0: return
                psi = math.degrees(math.atan2(Y, S0))
                t = math.radians(th)
                lean = math.degrees(math.atan2(Sm * math.sin(t), S_r + Sm * math.cos(t)))
                score = lean - 2 * max(0, abs(psi) - 8)
                if best is None or score > best[0]:
                    best = (score, lean, S0 / M, psi, [(names[k], tuple(np.round(c, 1)), o) for k, (c, o, m) in enumerate(chosen)])
                return
            for c, o, m in cand[names[i]][:60]:
                if any(overlap(c, o, c2, o2) for c2, o2, _ in chosen): continue
                rec(i + 1, chosen + [(c, o, m)])
        rec(0, [])
        if best: res.append((th, best))
    return res


if __name__ == "__main__":
    for name in ("round", "square", "square_ringout"):
        for ws in (True, False):
            for coins in (True, False):
                print(f"== map {name}, WS motor {'on arm' if ws else 'fixed (direct drive, front)'}, coins {coins}")
                for th, (score, lean, com, psi, lay) in solve(name, ws, coins):
                    print(f"  swing {th:3d}: lean {lean:5.1f} deg, COM depth {com:5.1f} mm, pitch offset {psi:5.1f} deg, {lay}")
