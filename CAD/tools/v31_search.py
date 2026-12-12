"""Grid search over v3.1 layouts (stepper carriage angle, coins on the carriage, battery spot, main motor tilt, fixed
coins) with the frame hanging level (|pitch| <= 5 deg)."""
import math, itertools
import v31_est as E


def run():
    rows = []
    for T in (12, 20, 30, 40):
        for th in (-60, -50, -40, -30, -20, -10, 0):
            for nc in (0, 4, 6, 8, 10, 12):
                for side in ("below", "above"):
                    if nc == 0 and side == "above":
                        continue
                    a = math.radians(th + (-47 if side == "below" else 47))
                    cp = (50 * math.cos(a), 50 * math.sin(a))
                    for bat in ((0, -72), (-25, -70), (-40, -62), (25, -70)):
                        for nf in (0, 3, 6):
                            for fp in ((-20, -80), (-45, -70)):
                                if nf == 0 and fp != (-20, -80):
                                    continue
                                r = E.est(T=T, th=th, coins=nc, coin_pos=cp, bat=bat, n_fix=nf, fix_pos=fp, travel=28)
                                if abs(r["pitch"]) <= 5:
                                    rows.append((r, dict(T=T, th=th, nc=nc, side=side, bat=bat, nf=nf, fp=fp, cp=tuple(round(c) for c in cp))))
    return rows


if __name__ == "__main__":
    rows = run()
    for dmin in (11.43, 12.0, 13.0):
        ok = [x for x in rows if x[0]["depth"] >= dmin]
        ok.sort(key=lambda x: -x[0]["lean"])
        print(f"== depth >= {dmin}: best leans")
        for r, k in ok[:8]:
            print(f"  lean {r['lean']:5.1f} depth {r['depth']:5.2f} pitch {r['pitch']:5.1f} m*dx {r['mdx']:5.2f} | {k}")
