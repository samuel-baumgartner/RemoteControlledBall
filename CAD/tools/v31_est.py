"""Quick lean / depth / pitch estimate for v3.1 layouts, built on the v3 mass breakdown (_v31_mass.py)."""
import math, itertools

SHELL = 0.382
# v3 fixed parts without main motor + pinion, battery, coins, weight-shift parts (kg, kg mm)
M0, SZ0, Y0 = 1.228 - 0.2917, 1.96, -1.27


def est(T=12.0, th=-20.0, rho=55.0, bat=(0.0, -51.5), coins=0, coin_pos=None, n_fix=0, fix_pos=(0, -82), travel=27.0,
        carriage=0.045):
    a = math.radians(191.5 + (T - 12.0))
    mm = [(0.2917, 46.0 * math.cos(a), 46.0 * math.sin(a))]
    t = math.radians(th)
    mov = [(0.281, rho * math.cos(t), rho * math.sin(t)), (carriage, rho * math.cos(t), rho * math.sin(t))]
    if coins:
        cy, cz = coin_pos
        mov.append((0.0132 * coins, cy, cz))
    fix = mm + [(0.08, bat[0], bat[1])] + ([(0.0132 * n_fix,) + tuple(fix_pos)] if n_fix else [])
    m_mov = sum(m for m, y, z in mov)
    Sz = SZ0 + sum(-m * z for m, y, z in fix + mov)
    Y = Y0 + sum(m * y for m, y, z in fix + mov)
    S = math.hypot(Sz, Y)
    M = M0 + sum(m for m, *_ in fix) + m_mov + SHELL
    lean = math.degrees(math.atan2(m_mov * travel, S))
    return dict(mdx=m_mov * travel, S=S, depth=S / M, lean=lean, pitch=math.degrees(math.atan2(Y, Sz)), M=M)


def show(tag, r):
    print(f"{tag:58s} m*dx {r['mdx']:5.2f}  S {r['S']:5.2f}  lean {r['lean']:5.1f}  depth {r['depth']:5.2f}  pitch {r['pitch']:5.1f}")


if __name__ == "__main__":
    print("v3: m*dx  9.95  S 24.10  lean  22.4  depth 11.43  pitch   2.3")
    for T in (12, 25, 35):
        for th in (-35, -20, -5):
            for coins, cp in ((0, None), (6, (45, -60)), (12, (45, -60)), (12, (60, -20))):
                for bz in (-51.5, -72):
                    show(f"T{T} th{th} coins {coins}@{cp} bat z{bz}", est(T=T, th=th, coins=coins, coin_pos=cp, bat=(0, bz)))
