"""Stock-following R8 lanes with independent early lateral waypoints."""
from math import cos, dist, sin
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize

OWN = Path(__file__).resolve().parent
sys.path[:0] = [str(OWN.parent / name) for name in (
    "solidcraft-220-ball-service-closure",
    "solidcraft-220-ball-integrated",
    "solidcraft-220-ball-dual-path",
)]

from integrate import doc, read, write
from wire import geometry_rows

R = 8.
AXIS = np.array([1., 0., 0.])
POSES = [(0., 0., 0.), (0., 0., 1.5), (0., 0., 3.),
         (0., 0., 4.5), (0., 0., 6.), (0., 1.1, 6.),
         (0., 2.2, 6.), (0., 2.2, 8.), (0., 2.2, 10.)]


def unit(vector):
    return vector / np.linalg.norm(vector)


def line(a, b):
    return ("line", tuple(a), tuple(b), dist(a, b))


def arc(p, u, v, angle):
    side = unit(v - (u @ v) * u)
    return ("arc", tuple(p + R * side), tuple(-side), tuple(u), angle, R)


def reserve(a, b, angle):
    """Use the installed B09 orientation, orthogonally projected onto its moving axis."""
    u = unit(b - a)
    e = unit(AXIS - u[0] * u)
    lead = (dist(a, b) - 4 * R * sin(angle)) / 2
    p = a + lead * u
    result = [line(a, p)]
    for index, (start, end) in enumerate(zip((0, angle, 0, -angle), (angle, 0, -angle, 0))):
        d0 = cos(start) * u + sin(start) * e
        direction = (-1 if index in (1, 2) else 1)
        side = direction * (-sin(start) * u + cos(start) * e)
        result.append(("arc", tuple(p + R * side), tuple(-side), tuple(d0), angle, R))
        p = p + R * (sin(angle) * d0 + (1 - cos(angle)) * side)
    assert dist(p + lead*u, b) < 1e-8
    return result + [line(p,b)]


def endpoints(section):
    if section[0]=="line":
        _,a,b,_=section
        direction=unit(np.array(b)-a)
        return a,b,direction,direction
    _,center,radial,tangent,angle,radius=section
    c,r,t=(np.array(x) for x in (center,radial,tangent))
    return c+radius*r,c+radius*(cos(angle)*r+sin(angle)*t),t,-sin(angle)*r+cos(angle)*t


class Lane:
    def __init__(self, model, name, data):
        self.name = name
        self.uses_reserve = name == "B"
        features = {f["name"]: f for f in doc(model)["features"]}
        lines = [features[f"Converter {name} section {i:02}"] for i in range(3,16,2)]
        bases = np.array([f["base"] for f in lines])
        dirs = np.array([f["axis"] for f in lines])
        corners = []
        for p,q,u,v in zip(bases[:-1], bases[1:], dirs[:-1], dirs[1:], strict=True):
            a, _ = np.linalg.lstsq(np.column_stack((u,-v)),q-p,rcond=None)[0]
            corners.append(p + a*u)
        self.start = bases[0]
        self.tangent = dirs[0]
        self.seam = np.array(data["seam"])
        self.budget = data["flexible"] - data["prefix"][3][2] - data["tray_jacket"]
        stock_angle = 0.
        if self.uses_reserve:
            old = OWN.parent/"solidcraft-220-ball-service-closure/receipts/Mini560-B-reserve-trial.json"
            stock_angle = read(old)["B09_replacement_segments"][1][4]
        self.stock = np.r_[dist(corners[0], self.start), np.ravel(corners[1:-1]),
                           dist(corners[-1], self.seam), stock_angle]
        assert abs(self.measure(self.stock, (0.,0.,0.))[0] - self.budget) < 1e-7

    def data(self, controls, pose):
        finish = self.seam + pose
        p = np.vstack((self.start, self.start+controls[0]*self.tangent,
                       controls[1:-2].reshape(-1,3), finish-controls[-2]*AXIS, finish))
        vector = np.diff(p,axis=0)
        spans = np.linalg.norm(vector,axis=1)
        directions = vector / spans[:,None]
        theta = np.arccos(np.clip(np.sum(directions[1:]*directions[:-1],axis=1), -1., 1.))
        trim = R*np.tan(theta/2)
        real = spans - np.r_[0.,trim] - np.r_[trim,0.]
        return p, directions, theta, trim, real

    def measure(self, controls, pose):
        _, _, theta, _, real = self.data(controls, pose)
        eta = controls[-1]
        free = real.copy()
        free[3] -= 4*R*sin(eta)
        return real.sum()+R*theta.sum()+4*R*(eta-sin(eta)), free

    def recipe(self, controls, pose):
        p, directions, theta, trim, free = self.data(controls, pose)
        assert min(free)>0
        recipe = []
        for i,u in enumerate(directions):
            a = p[i] + (trim[i-1]*u if i else 0)
            b = p[i+1] - (trim[i]*u if i < len(trim) else 0)
            if i == 3 and controls[-1]>1e-7:
                recipe.extend(reserve(a,b,controls[-1]))
            else:
                recipe.append(line(a,b))
            if i < len(theta):
                recipe.append(arc(b,u,directions[i+1],theta[i]))
        links=[endpoints(section) for section in recipe]
        assert dist(links[0][0],self.start)<1e-7 and dist(links[0][2],self.tangent)<1e-7
        assert dist(links[-1][1],self.seam+pose)<1e-7 and dist(links[-1][3],AXIS)<1e-7
        for left,right in zip(links,links[1:]):
            assert dist(left[1],right[0])<1e-7 and dist(left[3],right[2])<1e-7
        assert abs(sum(q[3] if q[0]=="line" else q[4]*q[5] for q in recipe)-
                   self.measure(controls,pose)[0])<1e-7
        return recipe

    def fit(self, initial, pose, extra=0., bias=None):
        reference = self.stock.copy()
        if bias is not None:
            reference += bias
        weight = np.ones(len(reference))
        weight[-1] = 32.
        target = self.budget + extra
        minimum_run = .25

        def objective(x):
            delta = (x-reference) * weight
            return float(delta @ delta)

        angle_bounds = (0.,1.4) if self.uses_reserve else (0.,0.)
        bounds = [(3.,26.), *[(v-12,v+12) for v in self.stock[1:-2]], (1.,24.), angle_bounds]
        if max(abs(np.asarray(pose))) < 1e-10 and extra == 0. and bias is None:
            return self.stock.copy()
        result = minimize(objective, initial, method="SLSQP", bounds=bounds,
                          constraints=(
                              {"type":"eq", "fun":lambda x: self.measure(x,pose)[0]-target},
                              {"type":"ineq", "fun":lambda x: self.measure(x,pose)[1]-minimum_run},
                          ), options={"ftol":3e-11,"maxiter":180})
        measured, free = self.measure(result.x,pose)
        if abs(measured-target)>3e-7 or min(free)<minimum_run-1e-4:
            return None
        return result.x


def main(model, output):
    lanes = {n: Lane(model,n,data) for n,data in geometry_rows(model)}
    results = []
    controls = {n: lane.stock for n,lane in lanes.items()}
    for pose in POSES:
        row = {"translation_mm":pose,"lanes":{}}
        for n,lane in lanes.items():
            x = lane.fit(controls[n],pose)
            if x is not None:
                controls[n] = x
                length, free = lane.measure(x,pose)
                row["lanes"][n] = {"controls":x.tolist(), "length_mm":length,
                                   "min_free_straight_mm":min(free),"recipe":lane.recipe(x,pose)}
        results.append(row)
        print("lanes",pose,{n:(r["length_mm"],r["min_free_straight_mm"]) for n,r in row["lanes"].items()},flush=True)
    write(output, results)


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
