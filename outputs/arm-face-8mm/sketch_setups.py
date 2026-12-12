#!/usr/bin/env python3
"""Schematic of the elbow-drive layouts. Does not touch the FreeCAD model."""

import math
from PIL import Image, ImageDraw, ImageFont

OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbow-drive-setups.png"
S = 2

BG = (246, 243, 236)
INK = (28, 30, 34)
MUTED = (88, 90, 96)
STRUCT = (58, 60, 66)
SHELL_FILL = (226, 228, 230)
SHELL_LINE = (92, 96, 102)
ARM = (188, 190, 194)
ARM_LINE = (62, 64, 70)
MOTOR = (214, 114, 32)
MOTOR_LINE = (132, 64, 12)
SHAFT = (22, 108, 214)
DRUM = (184, 40, 42)
CABLE = (22, 22, 24)
GEAR_C = (22, 122, 68)
BELT = (168, 86, 22)
FLEX = (112, 58, 168)
PANEL = (255, 253, 250)
RULE = (214, 210, 200)
WARN = (146, 74, 46)
WHITE = (255, 253, 250)
TUBE = (198, 200, 204)

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, px):
    return ImageFont.truetype(path, max(1, int(round(px * S))))


F_TITLE = font(FONTB, 26)
F_H = font(FONTB, 18)
F = font(FONT, 15)
F_S = font(FONT, 13)
F_XS = font(FONT, 12)


class D:
    def __init__(self, image):
        self.d = ImageDraw.Draw(image)
        self.s = S

    def p(self, x, y):
        return (x * self.s, y * self.s)

    def line(self, pts, fill, width=2):
        self.d.line([self.p(*q) for q in pts], fill=fill, width=max(1, int(round(width * self.s))))

    def rect(self, box, fill=None, outline=None, width=2):
        x0, y0, x1, y1 = box
        kw = {}
        if fill is not None:
            kw["fill"] = fill
        if outline is not None:
            kw["outline"] = outline
            kw["width"] = max(1, int(round(width * self.s)))
        self.d.rectangle([x0 * self.s, y0 * self.s, x1 * self.s, y1 * self.s], **kw)

    def ellipse(self, box, fill=None, outline=None, width=2):
        x0, y0, x1, y1 = box
        kw = {}
        if fill is not None:
            kw["fill"] = fill
        if outline is not None:
            kw["outline"] = outline
            kw["width"] = max(1, int(round(width * self.s)))
        self.d.ellipse([x0 * self.s, y0 * self.s, x1 * self.s, y1 * self.s], **kw)

    def poly(self, pts, fill=None, outline=None, width=2):
        self.d.polygon([self.p(*q) for q in pts], fill=fill)
        if outline is not None:
            self.line(list(pts) + [pts[0]], outline, width)

    def text(self, xy, text, fnt, fill=INK):
        self.d.text(self.p(*xy), text, font=fnt, fill=fill)

    def textw(self, text, fnt):
        return fnt.getlength(text) / self.s


def wrap(text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) / S <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def circle(dr, c, r, fill=None, outline=INK, width=2):
    dr.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=fill, outline=outline, width=width)


def gear(dr, c, r, fill, outline, teeth=11, tooth=4.5, hole=4):
    for i in range(teeth):
        a = i * 2 * math.pi / teeth + 0.2
        p0 = (c[0] + (r - 1) * math.cos(a), c[1] + (r - 1) * math.sin(a))
        p1 = (c[0] + (r + tooth) * math.cos(a), c[1] + (r + tooth) * math.sin(a))
        dr.line([p0, p1], outline, 3)
    circle(dr, c, r, fill=fill, outline=outline, width=2)
    circle(dr, c, hole, fill=WHITE, outline=outline, width=2)


def external_tangents(p1, r1, p2, r2):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    vx, vy = dx / dist, dy / dist
    c = (r1 - r2) / dist
    h = math.sqrt(max(0.0, 1.0 - c * c))
    out = []
    for sign in (1.0, -1.0):
        nx = vx * c - sign * h * vy
        ny = vy * c + sign * h * vx
        out.append(((p1[0] + r1 * nx, p1[1] + r1 * ny), (p2[0] + r2 * nx, p2[1] + r2 * ny)))
    return out


def mesh_center(target, target_r, toward, gear_r):
    dx, dy = toward[0] - target[0], toward[1] - target[1]
    dist = math.hypot(dx, dy)
    reach = target_r + gear_r - 2
    return (target[0] + reach * dx / dist, target[1] + reach * dy / dist)


def rim_point(center, radius, toward):
    dx, dy = toward[0] - center[0], toward[1] - center[1]
    dist = math.hypot(dx, dy) or 1
    return (center[0] + radius * dx / dist, center[1] + radius * dy / dist)


def arc_arrow(dr, c, r, a0, a1, fill, width=2):
    n = 28
    pts = [
        (
            c[0] + r * math.cos(a0 + (a1 - a0) * i / n),
            c[1] + r * math.sin(a0 + (a1 - a0) * i / n),
        )
        for i in range(n + 1)
    ]
    dr.line(pts, fill, width)
    end, prev = pts[-1], pts[-4]
    ang = math.atan2(end[1] - prev[1], end[0] - prev[0])
    for s in (0.45, -0.45):
        dr.line(
            [
                end,
                (
                    end[0] + 8 * math.cos(ang + math.pi + s),
                    end[1] + 8 * math.sin(ang + math.pi + s),
                ),
            ],
            fill,
            width,
        )


def samples(path, n):
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])]
    total = sum(lengths) or 1
    out = []
    for i in range(n + 1):
        left = total * i / n
        for (a, b), length in zip(zip(path, path[1:]), lengths):
            if left <= length or i == n:
                u = 0 if length == 0 else min(1.0, left / length)
                x = a[0] + (b[0] - a[0]) * u
                y = a[1] + (b[1] - a[1]) * u
                nx = -(b[1] - a[1]) / length if length else 0
                ny = (b[0] - a[0]) / length if length else 1
                out.append((x, y, nx, ny, left / total))
                break
            left -= length
    return out


def layout(cy):
    return {
        "cy": cy,
        "shell": (210, cy),
        "sr": 124,
        "motor": (102, cy - 24, 158, cy + 24),
        "mp": (184, cy),
        "sp": (232, cy),
        "bearing": (338, cy - 32, 406, cy + 32),
        "tube0": 360,
        "tube1": 548,
        "jaw1": 628,
        "pinion": (668, cy),
        "pin_r": 14,
        "elbow": (858, cy + 148),
        "el_r": 26,
    }


def draw_machine(dr, a, inner=True):
    cy = a["cy"]
    shell, sr = a["shell"], a["sr"]
    circle(dr, shell, sr, fill=SHELL_FILL, outline=SHELL_LINE, width=2)

    x0, y0, x1, y1 = a["motor"]
    dr.rect(a["motor"], fill=MOTOR, outline=MOTOR_LINE, width=2)
    mp, sp = a["mp"], a["sp"]
    dr.line([(x1, cy), mp], MOTOR_LINE, 3)
    for side in (1, -1):
        dr.line([(mp[0], cy + side * 11), (sp[0], cy + side * 14)], BELT, 3)
    circle(dr, mp, 11, fill=(252, 220, 184), outline=MOTOR_LINE, width=2)
    circle(dr, sp, 14, fill=(198, 224, 246), outline=SHAFT, width=2)
    circle(dr, mp, 3, fill=MOTOR_LINE, outline=None)
    circle(dr, sp, 3.5, fill=SHAFT, outline=None)

    elbow = a["elbow"]
    arm = [
        (500, cy + 6),
        (748, cy + 20),
        (812, cy + 112),
        (836, cy + 140),
        (812, cy + 156),
        (786, cy + 122),
        (724, cy + 40),
        (500, cy + 26),
    ]
    dr.poly(arm, fill=ARM, outline=ARM_LINE, width=2)
    dr.poly(
        [
            (846, cy + 172),
            (874, cy + 176),
            (886, cy + 216),
            (860, cy + 220),
        ],
        fill=ARM,
        outline=ARM_LINE,
        width=2,
    )

    bx0, by0, bx1, by1 = a["bearing"]
    dr.rect(a["bearing"], fill=(214, 216, 220), outline=STRUCT, width=2)
    dr.rect((bx0 + 14, cy - 14, bx1 - 14, cy + 14), fill=WHITE, outline=STRUCT, width=2)

    tube0, tube1, jaw1 = a["tube0"], a["tube1"], a["jaw1"]
    dr.poly(
        [
            (tube0, cy - 4),
            (tube1, cy - 4),
            (jaw1, cy - 13),
            (jaw1, cy - 25),
            (tube1, cy - 13),
            (tube0, cy - 13),
        ],
        fill=TUBE,
        outline=STRUCT,
        width=2,
    )
    dr.poly(
        [
            (tube0, cy + 4),
            (tube1, cy + 4),
            (jaw1, cy + 13),
            (jaw1, cy + 25),
            (tube1, cy + 13),
            (tube0, cy + 13),
        ],
        fill=TUBE,
        outline=STRUCT,
        width=2,
    )

    if inner:
        dr.line([sp, a["pinion"]], SHAFT, 4)

    dr.text((126, cy - 62), "elbow motor", F_S, INK)
    dr.text((156, cy - 104), "shell", F_S, MUTED)
    dr.text((196, cy - 30), "belt", F_XS, BELT)
    dr.text((bx0 + 8, cy + 36), "bearing", F_XS, MUTED)
    dr.text((430, cy + 18), "outer shaft", F_XS, MUTED)
    dr.text((566, cy - 40), "split", F_XS, MUTED)
    if inner:
        dr.text((268, cy - 48), "inner shaft", F_XS, SHAFT)


def draw_elbow(dr, c, r=26):
    circle(dr, c, r, fill=(255, 236, 236), outline=DRUM, width=3)
    circle(dr, c, r - 8, fill=None, outline=DRUM, width=2)
    circle(dr, c, 4, fill=DRUM, outline=None)


def panel_frame(dr, box, accent, title):
    x, y, w, h = box
    dr.rect((x, y, x + w, y + h), fill=PANEL, outline=RULE, width=2)
    dr.rect((x, y, x + 8, y + h), fill=accent, outline=None)
    dr.text((x + 22, y + 12), title, F_H, INK)


def caption(dr, box, text, fill=MUTED):
    x, y, w, h = box
    lines = wrap(text, F_S, w - 44)
    top = y + h - 14 - 17 * len(lines)
    for i, line in enumerate(lines):
        dr.text((x + 22, top + i * 17), line, F_S, fill)


def setup_belt(dr, box):
    panel_frame(dr, box, SHAFT, "1    Inner shaft, belt loop on the arm")
    a = layout(box[1] + 178)
    draw_machine(dr, a, inner=True)
    cy = a["cy"]
    pinion = a["pinion"]
    elbow = a["elbow"]
    drum = (pinion[0], cy + a["pin_r"] + 17)
    gear(dr, pinion, a["pin_r"], (214, 232, 250), SHAFT, teeth=10, tooth=4, hole=3)
    dr.line([a["sp"], pinion], SHAFT, 4)
    circle(dr, pinion, 3, fill=SHAFT, outline=None)
    gear(dr, drum, 17, (255, 226, 226), DRUM, teeth=12, tooth=4, hole=4)
    for t1, t2 in external_tangents(drum, 17, elbow, a["el_r"]):
        dr.line([t1, t2], CABLE, 3)
    draw_elbow(dr, elbow, a["el_r"])
    circle(dr, drum, 17, fill=(255, 226, 226), outline=DRUM, width=2)
    circle(dr, drum, 10, fill=None, outline=DRUM, width=2)
    circle(dr, drum, 4, fill=DRUM, outline=None)
    arc_arrow(dr, (500, cy), 26, -2.55, -0.55, STRUCT, 2)
    dr.text((412, cy - 46), "turns the arm", F_XS, MUTED)
    dr.text((600, cy + 64), "gear on the arm", F_XS, DRUM)
    dr.text((748, cy + 112), "one belt loop", F_XS, INK)
    dr.text((elbow[0] + 32, elbow[1] - 6), "elbow", F_S, DRUM)
    caption(
        dr,
        box,
        "A belt in the shell turns the inner shaft. Out past the split, that shaft turns a gear whose axle is mounted on the arm. One belt loop runs from that gear to the elbow, and both of its pulleys ride on the arm.",
    )


def setup_rod(dr, box):
    panel_frame(dr, box, GEAR_C, "2    Inner shaft, rod along the arm")
    a = layout(box[1] + 178)
    draw_machine(dr, a, inner=True)
    cy = a["cy"]
    pinion = a["pinion"]
    elbow = a["elbow"]
    gear(dr, pinion, a["pin_r"], (214, 232, 250), SHAFT, teeth=10, tooth=4, hole=3)
    dr.line([a["sp"], pinion], SHAFT, 4)
    mate = mesh_center(pinion, a["pin_r"], (pinion[0] + 16, cy + 70), 14)
    end = mesh_center(elbow, a["el_r"], mate, 13)
    dr.line([mate, end], GEAR_C, 5)
    gear(dr, mate, 14, (214, 238, 220), GEAR_C, teeth=10, tooth=4, hole=3)
    draw_elbow(dr, elbow, a["el_r"])
    gear(dr, end, 13, (214, 238, 220), GEAR_C, teeth=9, tooth=4, hole=3)
    dr.text((mate[0] + 28, cy - 28), "bevel", F_XS, GEAR_C)
    dr.text((636, cy + 86), "rod on the arm", F_XS, GEAR_C)
    dr.text((elbow[0] + 32, elbow[1] - 6), "elbow", F_S, DRUM)
    caption(
        dr,
        box,
        "Same inner shaft through the hollow shoulder. A bevel at the tip turns a rod that lies along the arm, and a second bevel at the elbow turns the pulley. The rod and both bevel housings are carried by the arm.",
    )


def setup_flex(dr, box):
    panel_frame(dr, box, FLEX, "3    One flexible shaft")
    a = layout(box[1] + 178)
    draw_machine(dr, a, inner=False)
    cy = a["cy"]
    elbow = a["elbow"]
    end = mesh_center(elbow, a["el_r"], (700, cy + 10), 12)
    path = [a["sp"], (620, cy), (730, cy + 28), end]
    core = [(x + nx * 3.1 * math.sin(t * 2 * math.pi * 13), y + ny * 3.1 * math.sin(t * 2 * math.pi * 13))
            for x, y, nx, ny, t in samples(path, 140)]
    arm_path = [(620, cy), (730, cy + 28), end]
    for sign in (1, -1):
        wall = [(x + nx * sign * 7, y + ny * sign * 7) for x, y, nx, ny, _t in samples(arm_path, 40)]
        dr.line(wall, (154, 124, 190), 2)
    dr.line(core, FLEX, 3)
    dr.rect((604, cy - 16, 636, cy + 16), fill=WHITE, outline=FLEX, width=2)
    draw_elbow(dr, elbow, a["el_r"])
    gear(dr, end, 12, (236, 224, 248), FLEX, teeth=8, tooth=3.5, hole=3)
    dr.text((248, cy - 72), "core, free in the tube", F_XS, FLEX)
    dr.text((650, cy - 18), "casing fixed to the arm", F_XS, FLEX)
    dr.text((elbow[0] + 32, elbow[1] - 6), "elbow", F_S, DRUM)
    caption(
        dr,
        box,
        "One core runs from the motor pulley through the hollow shaft and bends down the arm. From the split onward its casing is clamped to the arm, so the arm spins around the core.",
    )


def setup_spiral(dr, box):
    panel_frame(dr, box, WARN, "4    Loose coil in the cap")
    a = layout(box[1] + 178)
    draw_machine(dr, a, inner=False)
    cy = a["cy"]
    elbow = a["elbow"]
    center = (294, cy)
    start, end_a = math.pi, 5.5 * math.pi
    turns_pts = []
    n = 180
    for i in range(n + 1):
        t = i / n
        ang = start + (end_a - start) * t
        rad = 8 + 32 * t
        turns_pts.append((center[0] + rad * math.cos(ang), center[1] + rad * math.sin(ang)))
    dr.line([a["sp"], turns_pts[0]], CABLE, 3)
    dr.line(turns_pts, CABLE, 3)
    outer = turns_pts[-1]
    approach = (760, cy - 46)
    tip = rim_point(elbow, a["el_r"], approach)
    dr.line([outer, (outer[0] + 24, cy - 46), approach, tip], CABLE, 3)
    draw_elbow(dr, elbow, a["el_r"])
    dr.text((236, cy - 96), "coil around the axle", F_XS, INK)
    dr.text((620, cy - 64), "one loose cable", F_XS, MUTED)
    dr.text((elbow[0] + 32, elbow[1] - 6), "elbow", F_S, DRUM)
    caption(
        dr,
        box,
        "The cable is loose in the cap, coiled around the axle. The coil holds slack for about one turn of the arm. After that the cable wraps tight on the axle.",
        fill=WARN,
    )


def legend(dr, x, y):
    items = [
        (MOTOR, "elbow motor"),
        (SHAFT, "inner shaft"),
        (STRUCT, "outer shaft and arm"),
        (DRUM, "elbow pulley"),
        (CABLE, "belt or cable"),
    ]
    cursor = x
    for color, label in items:
        dr.rect((cursor, y + 3, cursor + 16, y + 15), fill=color, outline=None)
        dr.text((cursor + 22, y), label, F_S, INK)
        cursor += 22 + dr.textw(label, F_S) + 22


def main():
    width, height = 1000, 2272
    image = Image.new("RGB", (width * S, height * S), BG)
    dr = D(image)
    dr.text((32, 24), "Four ways to drive the elbow", F_TITLE, INK)
    dr.text(
        (32, 58),
        "Motor stays in the shell. Schematic side view: axle to the right, arm hanging down.",
        F,
        MUTED,
    )
    legend(dr, 32, 90)

    panels = (setup_belt, setup_rod, setup_flex, setup_spiral)
    y = 122
    for fn in panels:
        fn(dr, (28, y, 944, 500))
        y += 514

    note = (
        "On 1, 2 and 3 the elbow holds still during a shoulder turn when the elbow motor turns by that same angle. "
        "The motor puts the turn in, and the gear, the rod, or the casing on the arm takes it back out."
    )
    for i, line in enumerate(wrap(note, F, width - 64)):
        dr.text((32, y + 8 + i * 20), line, F, INK)

    image.save(OUT, "PNG")
    print(OUT, image.size)


if __name__ == "__main__":
    main()
