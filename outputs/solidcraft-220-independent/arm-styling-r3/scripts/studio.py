"""Render paired SolidCraft views, or save a settled geometry cache over MCP."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from zipfile import ZipFile


CAMERAS = {
    "detail": dict(target=[113, 17, -38], yaw=-.9, pitch=.66, distance=173, fov=.61),
    "left": dict(target=[-113, 17, -38], yaw=.9, pitch=.66, distance=173, fov=.61),
    "context": dict(target=[-2.618, 7, -2], yaw=-.30, pitch=.36, distance=415, fov=.63),
}
CASE_ORTHOGRAPHICS = {
    "side": dict(direction=[0, 0.8682431421242747, 0.49613893835715694],
                 up=[0, -0.49613893835715694, 0.8682431421242747]),
    "terminal": dict(direction=[-1, 0, 0], up=[0, -0.49613893835715694, 0.8682431421242747]),
}
RIGHT_ARM = ["InstalledPiece" + suffix for suffix in
             ("001", "039", "044", "048", "082", "091", "115", "118", "119")]
RIGHT_ARM.append("ShoulderRCouplingKey")
LEFT_ARM = ["InstalledPiece" + suffix for suffix in
            ("054", "055", "116", "140", "145", "147", "169", "201")]
LEFT_ARM.append("ShoulderLCouplingKey")
CLI = os.environ.get("SOLIDCRAFT_CLI", "solidcraft-cli")


class Session:
    def __init__(self, source, output, gpu=False):
        self.source = source
        self.output = output
        self.gpu = gpu
        self.index = 0

    def __enter__(self):
        args = [CLI, "mcp", "--headless", "--compact", "--structured",
                "--debug", "--max-file-size", "3GB", "--in", str(self.source)]
        for path in {self.source.parent, self.output.parent}:
            args.extend(["--allow-path", str(path)])
        if self.gpu:
            args.append("--render-gpu")
        self.process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, encoding="utf-8")
        self.call("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                     clientInfo=dict(name="rcball-arm", version="1")))
        self.send(dict(method="notifications/initialized"))
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait()
        self.process.stdout.close()

    def send(self, payload):
        self.process.stdin.write(json.dumps(dict(jsonrpc="2.0", **payload)) + "\n")
        self.process.stdin.flush()

    def call(self, method, params):
        self.index += 1
        self.send(dict(id=self.index, method=method, params=params))
        for line in self.process.stdout:
            reply = json.loads(line)
            if reply.get("id") == self.index:
                if "error" in reply:
                    raise RuntimeError(reply["error"])
                return reply["result"]
        raise RuntimeError(f"SolidCraft closed the session during {method}")

    def execute(self, command, **params):
        result = self.call("tools/call", dict(name="execute", arguments=dict(
            command=command, params=params, verbose=False)))
        if result.get("isError"):
            raise RuntimeError(result["content"])
        return result["structuredContent"]["result"]


def save_cache(sc, path):
    model = sc.execute("inspect.measure", names_only=True)
    for _ in range(45):
        report = sc.execute("file.save", path=str(path), cache=True, overwrite=True)
        with ZipFile(path) as saved:
            if {"cache/model.json", "cache/bodies.bin"} <= set(saved.namelist()):
                return {"save": report, "model": model}
        time.sleep(2)
    raise RuntimeError(f"Model cache remained incomplete: {report}")


def render(sc, path, view, raster=False):
    camera = CAMERAS[view]
    if view == "detail":
        sc.execute("browser.visibility", items=RIGHT_ARM, visible=True, isolate=True)
    elif view == "left":
        sc.execute("browser.visibility", items=LEFT_ARM, visible=True, isolate=True)
    settings = sc.execute("render.settings.set", name=view, set=dict(
        camera=camera, background=[235, 239, 240], width=950, height=690))["setup"]
    options = dict(settings=settings)
    if not raster:
        options.update(progressive=True, samples=48, max_depth=5,
                       seed=42, denoise=True, tone_map="aces_fitted")
    preflight = sc.execute("render.preflight", **options)
    print(json.dumps({"preflight_resolved": preflight.get("resolved")}), flush=True)
    job = sc.execute("render.start", **options)["job"]
    for _ in range(180):
        status = sc.execute("render.status", job=job)
        if status.get("frame") or status.get("state") in ("complete", "completed"):
            result = sc.execute("render.export", job=job, path=str(path), overwrite=True)
            return {"preflight": preflight, "export": result, "camera": camera}
        if status.get("error") or status.get("state") in ("error", "failed", "cancelled"):
            raise RuntimeError(status)
        time.sleep(1)
    raise RuntimeError(f"Render timed out: {status}")


def orthographic_profiles(sc):
    case = "InstalledPiece115"
    sc.execute("browser.visibility", items=[case], visible=True, isolate=True)
    profiles = {}
    for name, view in CASE_ORTHOGRAPHICS.items():
        report = sc.execute("drawing.view.snapshot", view=view, scale="1:1", shows="design",
                            visual_style="visible", chord_mm=0.01,
                            sheet=dict(size=dict(custom=dict(sides_mm=[130, 94]))))
        if {line["body"] for line in report["lines"]} != {case}:
            raise RuntimeError("Orthographic drawing did not isolate the requested case")
        profiles[name] = report
    return profiles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["save", "profiles", *CAMERAS])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    raster = args.mode == "context"
    with Session(source, output, gpu=args.mode in CAMERAS and not raster) as sc:
        if args.mode == "save":
            report = save_cache(sc, output)
        elif args.mode == "profiles":
            report = orthographic_profiles(sc)
        else:
            report = render(sc, output, args.mode, raster=raster)
    args.receipt.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
