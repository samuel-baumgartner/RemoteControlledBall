"""Pack 10 Rp tubes (axis y) on the WS cradle. Ring and shell are hard. Holders are not."""
import math

R = 9.575
T = 1.45
WALL = 1.6
# coin metal must leave room for the cup wall outside it
LIM = R + WALL + 0.4
SHELL = 93.0 - LIM + R  # outer wall inside 93
RING_X = (52.0, 63.5)
RING_R = 64.5 - (LIM - R)  # wall stays 1 mm off the tooth metal


def swing(x, y, z, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c - z * s, y, x * s + z * c


def blocked(x, y, z):
    """Cradle, motor and gears the coin may not enter. y is a coin centre along the tube."""
    if abs(x) < 24.6 and z < 1.2:
        return True
    if abs(x) < 22.0 and -90 < z < 1.2:
        return True
    if math.hypot(x, z) < 8.6:
        return True
    # pinion + shaft + boss, in front of the motor face
    if 63.5 < y < 76.5 and math.hypot(x, z + 28) < 12.5:
        return True
    if 69.0 < y < 76.5 and math.hypot(x, z) < 22.5:
        return True
    return False


def coin_ok(x, y, z):
    pts = [(x, y, z)]
    for k in range(12):
        a = 2 * math.pi * k / 12
        pts.append((x + R * math.cos(a), y, z + R * math.sin(a)))
    for px, py, pz in pts:
        if blocked(px, py, pz):
            return False
        if px * px + py * py + pz * pz > SHELL * SHELL:
            return False
        for deg in range(-90, 91, 3):
            X, Y, Z = swing(px, py, pz, deg)
            if X * X + Y * Y + Z * Z > SHELL * SHELL:
                return False
            if RING_X[0] < X < RING_X[1] and Y * Y + Z * Z > RING_R * RING_R:
                return False
    return True


def tube_ok(x, z, y0, y1):
    y = y0
    while y <= y1 + 1e-6:
        if not coin_ok(x, y, z):
            return False
        y += T
    return True


# candidate centres on a hex grid
cands = []
for iz in range(-80, 70):
    z = iz * 2.0
    for ix in range(-40, 41):
        x = ix * 2.0 + (1.0 if iz % 2 else 0.0)
        # representative y; refined per tube below
        if coin_ok(x, 45, z):
            cands.append((x, z))
print("xz candidates at y=45", len(cands))

# longest tube toward the battery (y down) and toward the gear (y up) for each centre
tubes = []
for x, z in cands:
    y_lo = 45.0
    while y_lo - T > 25 and coin_ok(x, y_lo - T, z):
        y_lo -= T
    y_hi = 45.0
    while y_hi + T < 82 and coin_ok(x, y_hi + T, z):
        y_hi += T
    n = int(round((y_hi - y_lo) / T)) + 1
    if n >= 4:
        tubes.append((n, x, z, y_lo, y_hi))
tubes.sort(reverse=True)
print("tubes", len(tubes), "longest", tubes[0] if tubes else None)

picked = []
for t in tubes:
    n, x, z, y0, y1 = t
    if any(math.hypot(x - px, z - pz) < 2 * R + 0.4 for _, px, pz, _, _ in picked):
        continue
    picked.append(t)

coins = sum(t[0] for t in picked)
ya = sum(t[0] * 3.0 * (t[3] + t[4]) / 2 / 1000 for t in picked)
sa = sum(t[0] * 3.0 * (-t[2]) / 1000 for t in picked)
print(f"packed tubes {len(picked)} coins {coins} Sa {sa:.2f} Ya {ya:.2f} CHF {coins*0.1:.2f}")
for n, x, z, y0, y1 in picked:
    print(f"  n {n:3}  x {x:6.1f} z {z:6.1f}  y {y0:5.1f}..{y1:5.1f}")
