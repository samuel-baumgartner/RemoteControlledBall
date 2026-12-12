"""Re-run the u-track-v2 tilt/accel model with the new drive bodies (from the SolidCraft STLs).
Variants: A = new bodies on top of every old allowance (upper bound), B = new bodies replace the
75 g/side 'Arm gear stack' estimate (they model exactly those gears, plate, shafts, bearings),
C = B and the 105 g 'stationary mounts and fasteners' allowance also dropped (bulkheads/brackets/screws modelled)."""
import json, sys, numpy as np, trimesh
import os; H = os.path.dirname(os.path.abspath(__file__)); U2 = H + "/../mirror/outputs/u-track-v2"; sys.path[:0] = [U2, H + "/../mirror/outputs/arm-swing-study"]
import os; os.chdir(U2)
_a = sys.argv; sys.argv = [sys.argv[0]]
import masses as M
sys.argv = _a
G, V = M.G, M.V
STL = "/tmp/solidcraft-mcp-720260-2c53f495/stl/"
meta = json.load(open("/tmp/solidcraft-mcp-720260-2c53f495/drive_meta.json"))
GEAR_DENSITY = 1.27          # printed gears/pulleys solid PETG
replaced = set(json.load(open(os.path.join(os.path.dirname(__file__) or ".", "/tmp/claude-1000/-home-cybersaemi-projects-RemoteControlledBall/f3ed0f6e-2662-4554-91b6-bc921663c32c/scratchpad/gen/existing.json"))))
new_rows, table = [], []
for x in meta:
    m3 = trimesh.load(STL + x["body"] + ".stl")
    vol = abs(m3.volume); com = m3.center_mass
    if x["role"] == "printed":
        g = vol * x["density"] / 1000
    elif x["mass"] is None and x["density"]:
        g = vol * x["density"] / 1000
    elif x["mass"] is None:
        g = vol * GEAR_DENSITY / 1000
    else:
        g = x["mass"]
    table.append((x["body"], round(g, 2), [round(c, 1) for c in com]))
    if g:
        new_rows.append(dict(name=x["body"], kind="mass", center=np.array(com), mass=g))
V.setup()
fixed0, carr, _ = M.cad_rows()
sh = M.shell_masses()
old_drive = [p for p in fixed0 if p["name"] in replaced]
others = [p for p in fixed0 if p["name"] not in replaced]
stack = [p for p in others if p["name"].startswith("Arm gear stack")]
others_nostack = [p for p in others if not p["name"].startswith("Arm gear stack")]
mounts = V.L.ALLOWANCE[1]
assert mounts[0].startswith("Stationary mounts"), mounts
res = {}
def run(tag, fixed, drop_mounts=False, **kw):
    kw.setdefault("shell_g", sh["v2_allowance_g"])
    if drop_mounts: V.L.ALLOWANCE[1] = (mounts[0], 0.0, mounts[2])
    try: r = M.evaluate(fixed, carr, **kw)
    finally: V.L.ALLOWANCE[1] = mounts
    res[tag] = r; return r
base = run("baseline (old drive rows)", fixed0)
A = run("A new on top of all allowances", others + new_rows)
B = run("B new replaces arm gear stack", others_nostack + new_rows)
C = run("C B + mounts allowance dropped", others_nostack + new_rows, drop_mounts=True)
for k, kw in [("fixed +50 g", dict(extra_fixed=50.0)), ("fixed -50 g", dict(extra_fixed=-50.0)),
              ("coins 2.3 g", dict(coin_g=2.3)), ("coins 3.0 g", dict(coin_g=3.0)), ("coins 4.0 g", dict(coin_g=4.0)),
              (f"shells full CAD {sh['new_solid_g']} g", dict(shell_g=sh["new_solid_g"]))]:
    for tag, fx, dm in (("A", others + new_rows, False), ("B", others_nostack + new_rows, False)):
        run(f"{tag} {k}", fx, drop_mounts=dm, **kw)
# lean at the software limit s_lim = 74.4 and the s where lean hits 49.5
import math
def lean_at(r, s):
    ss = np.array([c[0] for c in r["curve"]]); ll = np.array([c[1] for c in r["curve"]]); return float(np.interp(s, ss, ll))
def s_for(r, deg):
    ss = np.array([c[0] for c in r["curve"]]); ll = np.array([c[1] for c in r["curve"]])
    i = np.argmax(ll >= deg); return None if ll[i] < deg else float(np.interp(deg, ll[max(i-1,0):i+1], ss[max(i-1,0):i+1]))
print(f"old drive rows {sum(p['mass'] for p in old_drive):.1f} g | arm gear stack {sum(p['mass'] for p in stack):.1f} g | new drive rows {sum(p['mass'] for p in new_rows):.1f} g | mounts allowance {mounts[1]} g")
print(f"{'case':44s} tilt_max  lean@74.4  s@49.5  accel   Mc     D      f      total")
for k, r in res.items():
    print(f"{k:44s} {r['tilt_max']:7.2f}  {lean_at(r,74.4):8.2f}  {s_for(r,49.5) or float('nan'):6.1f}  {r['accel']:.3f}  {r['Mc_kg']:.4f} {r['D']:6.3f} {r['f']:6.3f} {r['total_kg']:.3f}")
json.dump(dict(results={k: {kk: vv for kk, vv in v.items()} for k, v in res.items()}, new_parts=table), open("/tmp/claude-1000/-home-cybersaemi-projects-RemoteControlledBall/f3ed0f6e-2662-4554-91b6-bc921663c32c/scratchpad/gen/masses_drive.json", "w"), indent=1, default=float)
# x13 shell allowance case for B, as the old report had it
run("B x13 shell allowance 422 g", others_nostack + new_rows, shell_g=422)
cases = {k: v for k, v in res.items() if not k.startswith("baseline")}
ss = np.linspace(0, G.S_MAX, 4000)
worst = np.max([[lean_at(c, s) for s in ss] for c in cases.values()], axis=0)
i = int(np.searchsorted(worst, 49.5)) - 1; s_lim = float(ss[max(i, 0)])
print(f"\nnew s_lim (worst case <= 49.5 deg) = {s_lim:.1f} mm, carriage xz {[round(v,2) for v in G.path_xz(s_lim)]}")
print(f"{'case':44s} tilt_max  lean@s_lim  accel  torque need/usable")
for k, r in res.items():
    print(f"{k:44s} {r['tilt_max']:7.2f}  {lean_at(r, s_lim):9.2f}  {r['accel']:.3f}  {r['main_torque_needed']:.3f}/{r['main_torque_usable']:.3f}")
