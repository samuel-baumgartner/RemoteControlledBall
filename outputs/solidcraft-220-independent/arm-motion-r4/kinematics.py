"""Read saved SolidCraft move features and evaluate signed rigid transforms."""
from collections import defaultdict
from functools import lru_cache
from math import atan2, cos, degrees, dist, radians, sin, sqrt
import ast
import operator
import re

INPUTS = tuple(f"{kind}{side}Input" for side in "LR" for kind in ("Side", "Pitch", "Hand"))
ANGLE_NAMES = (*INPUTS, "ShellRoll", "WS")
CASES = {"L": "InstalledPiece140", "R": "InstalledPiece115"}
LINKS = {"L": "InstalledPiece145", "R": "InstalledPiece119"}
FOREARMS = {"L": "InstalledPiece055", "R": "InstalledPiece044"}
SHELLS = ("InstalledPiece291", "InstalledPiece292")
FRAME = "ConnectedTrialFrame"
WATCH = (set(CASES.values()) | set(LINKS.values()) | set(FOREARMS.values()) | set(SHELLS)
         | {FRAME, "AxialRightBayFrame", "WSSun122", "InstalledPiece326", "MainStator", "InstalledPiece181", "InstalledPiece039",
            "InstalledPiece001", "InstalledPiece048", "InstalledPiece119", "InstalledPiece147",
            "InstalledPiece169", "InstalledPiece220", "InstalledPiece225",
            "HandRLowerJaw", "HandLLowerJaw", "HandRUpperJaw", "HandLUpperJaw",
            "PitchRBeltGuide", "PitchRBeltGuideClip", "PitchLPinionSupport", "PitchRPinionSupport"}
         | {f"{kind}{s}{suffix}" for s in "LR" for kind, suffixes in (
                ("Shoulder", ("CouplingKey",)), ("Side", ("Rotor", "Stator")),
                ("Pitch", ("Part005", "Part009", "Part010", "Part012", "Part013", "Part021",
                           "PinionShaft", "MotorPulley", "PinionPulley", "Belt")),
                ("Hand", ("Part005", "Part016", "Part024", "CaptiveHub", "CaptiveLock")))
            for suffix in suffixes})

UNITS = re.compile(r"(?<=[\d.])\s*(?:deg|mm)(?!\w)")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow}
FUNCTIONS = {"min": min, "max": max, "sqrt": sqrt, "abs": abs,
             "sin": lambda x: sin(radians(x)), "cos": lambda x: cos(radians(x))}


def read_expr(node, value):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name):
        return value(node.id)
    if isinstance(node, ast.BinOp):
        return OPS[type(node.op)](read_expr(node.left, value), read_expr(node.right, value))
    if isinstance(node, ast.UnaryOp):
        return (1 if isinstance(node.op, ast.UAdd) else -1) * read_expr(node.operand, value)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        return FUNCTIONS[node.func.id](*(read_expr(arg, value) for arg in node.args))
    raise ValueError(ast.dump(node))


@lru_cache(maxsize=4096)
def parse(expr):
    return ast.parse(UNITS.sub("", str(expr).replace("^", "**")), mode="eval").body


def row_map(doc, name):
    config = doc["configs"]
    row, = [r for r in config["rows"] if r["name"] == name]
    return list(zip(config["columns"], row["cells"], strict=True))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b, strict=True))


def add(a, b):
    return tuple(x+y for x, y in zip(a, b, strict=True))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y*w-z*v, z*u-x*w, x*v-y*u)


def apply_point(point, pivot, axis, angle, translation=(0, 0, 0)):
    v = sub(point, pivot)
    c, s = cos(radians(angle)), sin(radians(angle))
    w = cross(axis, v)
    proj = dot(axis, v) * (1-c)
    return tuple(p + t + c*x + s*y + proj*z
                 for p, t, x, y, z in zip(pivot, translation, v, w, axis, strict=True))


class Laws:
    def __init__(self, document):
        self.document = document
        self.saved = {p["name"]: p["expr"] for p in document["params"]}
        self.moves = defaultdict(list)
        for f in document["features"]:
            if f["type"] == "move":
                for name in f["bodies"]:
                    self.moves[name].append(f)

    def pose(self, row="Operating", changes=None):
        values = self.saved.copy()
        suppression = {}
        for key, v in row_map(self.document, row):
            if "param" in key:
                values[key["param"]] = v
            else:
                suppression[key["suppress"]] = v == "true"
        values.update(changes or {})

        @lru_cache(maxsize=None)
        def value(name):
            return read_expr(parse(values[name]), value)

        @lru_cache(maxsize=None)
        def evaluate(expr):
            return read_expr(parse(expr), value)

        @lru_cache(maxsize=None)
        def moves(name):
            rows = []
            for f in self.moves[name]:
                if suppression.get(f["id"], f.get("suppressed", False)):
                    continue
                angle = evaluate(f.get("angle", "0"))
                translation = tuple(map(evaluate, f.get("translate", ("0",)*3)))
                if angle or any(translation):
                    pivot, axis = f.get("origin", (0,)*3), f.get("rotate_axis", (0, 0, 1))
                    length = sqrt(dot(axis, axis))
                    if not length:
                        assert not angle, f
                        axis, length = (0, 0, 1), 1
                    rows.append((f["id"], tuple(pivot), tuple(a/length for a in axis), angle, translation))
            return tuple(rows)
        return value, moves

    def joint_commands(self, left, right, shell=0, ws=-2.1):
        changes = {}
        for side, (shoulder, pitch, fold) in zip("LR", (left, right), strict=True):
            parameter = side.lower()
            s, p, h = (f"{kind}{side}Input" for kind in ("Side", "Pitch", "Hand"))
            b, q, f = (f"{kind}_{parameter}" for kind in ("arm_angle", "elbow_pitch", "elbow_fold"))
            # Invert the archived affine laws by probing each signed motor input.
            zero, _ = self.pose(changes=dict.fromkeys(INPUTS, 0))
            def solve(out, control, goal):
                start, _ = self.pose(changes=changes)
                plus, _ = self.pose(changes={**changes, control:1})
                return (goal-start(out)) / (plus(out)-start(out))
            assert zero(b) == zero(q) == zero(f) == 0
            changes[s] = solve(b, s, shoulder)
            changes[p] = solve(q, p, pitch)
            changes[h] = solve(f, h, fold)
        return {**changes, "ShellRoll": shell, "WS": ws}


def transform(point, before, after):
    # Strip the identical prefix, then invert the tail of the saved neutral chain.
    prefix = 0
    for a, b in zip(before, after):
        if a != b:
            break
        prefix += 1
    for _, pivot, axis, angle, translation in reversed(before[prefix:]):
        point = apply_point(sub(point, translation), pivot, axis, -angle)
    for _, pivot, axis, angle, translation in after[prefix:]:
        point = apply_point(point, pivot, axis, angle, translation)
    return point


def witness(before, after, first, last):
    expected = transform(before, first, last)
    row = {"neutral_point_mm": before, "native_point_mm": after,
           "expected_point_mm": expected, "error_mm": dist(after, expected)}
    varying = list(set(last) - set(first))
    if len(varying) == 1 and not any(varying[0][4]) and all(not v[3] for v in first):
        fid, pivot, axis, target, _ = varying[0]
        # Static trailing translations move the line together with the part.
        trailing = last[last.index(varying[0])+1:]
        if all(not row[3] for row in trailing):
            pivot = transform(pivot, (), trailing)
            a, b = sub(before, pivot), sub(after, pivot)
            a, b = (sub(v, tuple(dot(v, axis)*n for n in axis)) for v in (a, b))
            radius = sqrt(dot(a, a))
            if radius > .001:
                measured = degrees(atan2(dot(axis, cross(a, b)), dot(a, b)))
                sign_error = (measured-target+180) % 360-180
                row.update(feature_id=fid, axis_point_mm=pivot, axis_direction=axis, radius_mm=radius,
                           signed_expected_deg=target, signed_measured_wrapped_deg=measured,
                           signed_angular_error_deg=sign_error)
    return row
