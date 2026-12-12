"""Reopen the cached CAD and check the placement and motion against layout.py."""
import hashlib
import json
import math
import subprocess
import tempfile
from zipfile import ZipFile

import numpy as np

from layout import ANGLE_LIMIT, DESIGN_NAME, OUT, PARTS

DESIGN = OUT / DESIGN_NAME


def verify():
    with ZipFile(DESIGN) as archive:
        manifest = json.loads(archive.read("cache/model.json"))
        assert hashlib.sha256(archive.read("cache/bodies.bin")).hexdigest() == manifest["payload"]
    opened = subprocess.check_output(["solidcraft-cli", "bench-open", str(DESIGN)], text=True)
    events = [json.loads(line) for line in opened.splitlines()]
    assert next(e for e in events if e["step"] == "evaluate")["recomputed"] == 0
    assert all(e.get("error") is None for e in events)

    angles = [0, -120, -90, -45, 45, 90, 120, 0]
    checks = []
    with tempfile.TemporaryDirectory(prefix="rcball-native-") as temporary:
        output = f"{temporary}/measure.json"
        for angle in angles:
            command = ["solidcraft-cli", "eval", "--in", str(DESIGN), "--quiet",
                       "--param", f"CarrierAngle={angle} deg", "--json-out", output]
            subprocess.run(command, check=True)
            with open(output) as f:
                model = json.load(f)
            by_name = {b["name"]: b for b in model["bodies"]}
            assert len(PARTS) == len(by_name) == model["body_count"]
            assert all(b["closed"] for b in by_name.values())
            assert all(not f.get("error") for f in model["timeline"])
            applied_angle = max(-ANGLE_LIMIT, min(angle, ANGLE_LIMIT))
            theta = math.radians(applied_angle)
            c, s = math.cos(theta), math.sin(theta)
            rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            max_delta = 0
            for p in PARTS:
                body = by_name[p["name"]]
                if p["name"].startswith(("Coin cage", "Coin cap")):
                    expected_volume = p["mass"] / 0.00127
                    assert math.isclose(body["volume_mm3"], expected_volume, abs_tol=1e-4)
                lo, hi = map(np.array, (body["bbox"]["min"], body["bbox"]["max"]))
                center = np.array(p["center"])
                dims = np.array(p["size"])
                if p["moves"]:
                    center = rot@center
                    if p["axis"] is None:
                        dims = np.abs(rot)@dims
                    else:
                        axis = rot[:, p["axis"]]
                        dims = abs(axis)*dims[p["axis"]] + 2*p["radius"]*np.sqrt(1-axis*axis)
                theoretical_lo, theoretical_hi = (center-dims/2, center+dims/2)
                max_delta = max(max_delta, np.max(abs(lo-theoretical_lo)),
                                np.max(abs(hi-theoretical_hi)))
            assert max_delta < 1e-6
            checks.append(dict(request_deg=angle, angle_deg=applied_angle, max_bbox_error_mm=float(max_delta),
                               closed_body_count=model["body_count"]))
    return dict(cached_reopen_recomputed=0, payload_sha256=manifest["payload"], checks=checks,
                model_sha256=hashlib.sha256(DESIGN.read_bytes()).hexdigest())


if __name__ == "__main__":
    results = verify()
    (OUT / "native-check.json").write_text(json.dumps(results, indent=2)+"\n")
    print(results)
