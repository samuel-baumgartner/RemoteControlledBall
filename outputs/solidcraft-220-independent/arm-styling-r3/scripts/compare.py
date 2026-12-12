"""Compose a matched SolidCraft GPU detail and orthographic case drawings."""
import argparse
import json
from math import ceil, cos, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PAPER = "#f4f6f6"
INK = "#20333a"
PETROL = "#20626c"
BACKGROUND = "#e9eeef"
FONT_ROOT = Path("/usr/share/fonts/truetype/dejavu")
SCALE = 4.2  # pixels per model mm in both orthographic views
AA = 3


def font(size, weight=""):
    return ImageFont.truetype(str(FONT_ROOT / f"DejaVuSans{weight}.ttf"), size)


def xy_on_paper(segment):
    if segment["type"] == "line":
        return [segment["a"], segment["b"]]
    if segment["type"] == "arc":
        cx, cy = segment["center"]
        r, start, sweep = (segment[key] for key in ("radius", "start", "sweep"))
        pieces = max(2, ceil(abs(sweep) * r * SCALE / 2))
        return [(cx + r * cos(start + sweep * i / pieces),
                 cy + r * sin(start + sweep * i / pieces)) for i in range(pieces + 1)]
    raise ValueError(f"Unknown projection segment kind {segment['type']}")


def profile(panel, stock, width, height):
    canvas = Image.new("RGB", (width * AA, height * AA), BACKGROUND)
    pen = ImageDraw.Draw(canvas)
    origin_on_paper = [p - e for p, e in zip(panel["boundary_mm"]["min"], panel["extents"]["min"])]
    center = [(lo + hi) / 2 for lo, hi in zip(stock["extents"]["min"], stock["extents"]["max"])]

    def px(p):
        x, y = (q - o - c for q, o, c in zip(p, origin_on_paper, center))
        return ((width / 2 + x * SCALE) * AA, (height / 2 - y * SCALE) * AA)

    for line in panel["lines"]:
        for piece in line["pieces"]:
            if piece["visibility"] == "visible":
                for seg in piece["path"]:
                    pen.line([px(p) for p in xy_on_paper(seg)], PETROL, width=4)
    return canvas.resize((width, height), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    margin, gap = 24, 16
    panel_w, panel_h = 660, 630
    sub_w, sub_h = (panel_w - gap) // 2, 370
    width = 2 * margin + 2 * panel_w + gap
    height = 1171
    canvas = Image.new("RGB", (width, height), PAPER)
    pen = ImageDraw.Draw(canvas)
    pen.text((margin, 20), "Ø220 slim arm", font=font(40, "-Bold"), fill=INK)
    stock = json.loads(args.scratch.joinpath("profiles-r2.json").read_text())
    for rev, label, x in (("r2", "R2 exterior", margin),
                          ("r3", "R3 slim", margin + panel_w + gap)):
        pen.text((x, 79), label, font=font(24, "-Bold"), fill=INK)
        image = Image.open(args.scratch / f"detail-{rev}.png").convert("RGB")
        # Fixed pixel crop in the matched 950 × 690 CAD camera.
        canvas.paste(image.crop((140, 0, 800, panel_h)), (x, 113))
        profiles = json.loads(args.scratch.joinpath(f"profiles-{rev}.json").read_text())
        for j, (view, caption) in enumerate((("side", "Case 115 · side"),
                                             ("terminal", "Case 115 · terminal front"))):
            left = x + j * (sub_w + gap)
            pen.text((left, 763), caption, font=font(17, "-Bold"), fill=INK)
            canvas.paste(profile(profiles[view], stock[view], sub_w, sub_h), (left, 792))
    canvas.save(args.output, optimize=True)


if __name__ == "__main__":
    main()
