"""Render the native driven WS packet through the accepted independent sweep."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from merge import WORK, digest, write
from native_checks import change, grouped, open_measure
from native_proof import BATTERY, CARRIER, FIXED, FRAME, MODEL, PLANET, SHELLS
from assembly import limit, metric

STATIONS = tuple(range(0, -91, -15)) + tuple(range(-75, 91, 15)) + tuple(range(75, -1, -15))


def render(target):
    directory = WORK / "native-animation"
    directory.mkdir(exist_ok=True)
    bodies = tuple(dict.fromkeys((*CARRIER, *PLANET, *FIXED, *BATTERY, FRAME, *SHELLS)))
    report = {"archive_sha256": digest(MODEL), "rasterizer": "SolidCraft headless CPU", "samples": []}
    frames = []
    with grouped(MODEL, "animated-WS", bodies) as sc:
        neutral = open_measure(sc, bodies)
        sc.execute("browser.visibility", items=list(bodies), visible=True)
        sc.execute("appearance.assign", bodies=list(SHELLS), color="#5cb1cd", opacity=.09)
        sc.execute("appearance.assign", bodies=[FRAME], color="#a6aebd", opacity=.28)
        sc.execute("appearance.assign", bodies=[CARRIER[0]], color="#df8c39", opacity=1)
        sc.execute("appearance.assign", bodies=[CARRIER[1]], color="#348477", opacity=1)
        sc.execute("appearance.assign", bodies=[BATTERY[0]], color="#8498a7", opacity=.25)
        sc.execute("appearance.assign", bodies=list(BATTERY[2:]), color="#b273d2", opacity=1)
        used = (CARRIER[0], CARRIER[1], PLANET[1])
        font = ImageFont.load_default(size=19)
        for index, station in enumerate(STATIONS):
            change(sc, {"WS": f"{station} deg"})
            name = directory / f"{index:02}.png"
            response = sc.call("tools/call", {"name": "screenshot", "arguments": {
                "view": "iso", "width": 760, "height": 490, "grid": False, "axes": False, "path": str(name)
            }})
            assert not response.get("isError") and name.is_file(), station
            with Image.open(name) as raw:
                frame = raw.convert("RGB")
            draw = ImageDraw.Draw(frame)
            draw.rectangle((0, 0, 760, 42), fill="#15222b")
            draw.text((15, 10), f"V5 native WS    {station:+d}°    |    Planet relative {3.4 * station:+.0f}°",
                      fill="white", font=font)
            frames.append(frame)
            current = metric(sc, used)
            report["samples"].append({"WS_deg": station, "planet_relative_deg": 3.4 * station,
                "native_centroids_mm": {n: current[n]["center_of_mass"] for n in used}})
        assert metric(sc, bodies) == neutral
    frames[0].save(target, save_all=True, append_images=frames[1:], loop=0, duration=260)
    report["restored"] = True
    report["gif_sha256"] = digest(target)
    write(WORK / "native-animation.json", report)


if __name__ == "__main__":
    limit(2350)
    render(Path(sys.argv[1]))
