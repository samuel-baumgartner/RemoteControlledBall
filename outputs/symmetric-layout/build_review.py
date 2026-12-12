"""Emit the native SolidCraft layout from the checked envelopes."""
import json

from layout import ANGLE_LIMIT, CAGE_BORE_RADIUS, CAGE_OPEN_END_Y, CARRIER_Y, OUT, PARTS

COLORS = {
    "main": "#c3a66f", "shoulder": "#5a8299",
    "hand": "#81799b", "pitch": "#6a91a7", "frame": "#84919b",
    "pivot": "#9eaab0", "carrier": "#44b2a1", "coins": "#9ae0d1",
    "battery": "#d5a960", "electronics": "#73877a",
}


def step(command, **params):
    return {"command": command, "params": params}


def cylinder(p):
    center = p["center"].copy()
    axis = p["axis"]
    center[axis] -= p["size"][axis]/2
    return step("solid.cylinder", body_name=p["name"], name=p["name"],
                radius=p["radius"], height=p["size"][axis], base=center,
                axis="XYZ"[axis], operation="new")


def box(p):
    length, width, height = p["size"]
    return step("solid.box", body_name=p["name"], name=p["name"],
                center=p["center"], length=length, width=width, height=height,
                operation="new")


def build_commands():
    fixed = [p for p in PARTS if not p["moves"]]
    moving = [p for p in PARTS if p["moves"]]
    commands = [step("parameters.add", name="CarrierAngle", expression="0 deg", unit="deg",
                     comment=f"Neutral at 0. Motor and coins travel from -{ANGLE_LIMIT} to +{ANGLE_LIMIT} deg.",
                     favorite=True)]
    for p in fixed + moving:
        commands.append(box(p) if p["axis"] is None else cylinder(p))
        n = p["name"]
        if n.startswith(("Pivot drop mount", "Pivot bearing seat", "Pivot bearing neck")) or n == "Carrier hub":
            y = p["center"][1]
            commands.append(step("solid.cylinder", radius=2.7, height=p["size"][1]+2,
                                 base=[0, y-p["size"][1]/2-1, 0], axis="Y",
                                 operation="cut", targets=[n], name=f"{n} shaft clearance"))
        if n.startswith("Coin cage"):
            x, _, z = p["center"]
            commands.append(step("solid.cylinder", radius=CAGE_BORE_RADIUS,
                                 height=2*CAGE_OPEN_END_Y+1,
                                 base=[x, CARRIER_Y-CAGE_OPEN_END_Y, z], axis="Y",
                                 operation="cut", targets=[n], name=f"{n} coin pocket"))
    commands.append(step("solid.move", bodies=[p["name"] for p in moving],
                         axis=[0, 1, 0], origin=[0, 0, 0],
                         angle=f"min(max(CarrierAngle, -{ANGLE_LIMIT} deg), {ANGLE_LIMIT} deg)",
                         name="Motor and coin carrier · operating sweep"))
    for group, color in COLORS.items():
        commands.append(step("appearance.assign", color=color,
                             bodies=[p["name"] for p in PARTS if p["group"] == group]))
    return commands


if __name__ == "__main__":
    (OUT / "build_commands.json").write_text(json.dumps(build_commands(), indent=2)+"\n")
