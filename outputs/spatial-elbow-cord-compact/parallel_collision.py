"""Read-only collision batches in fresh FreeCAD processes, never shared documents."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Mapping, Sequence


@dataclass(frozen=True)
class CollisionResult:
    volume: float
    bounds: tuple[float, ...] | None
    pid: int
    seconds: float
    cpu: int = -1

    def formatted_bounds(self) -> str:
        if self.bounds is None:
            return ""
        x0, x1, y0, y1, z0, z1 = self.bounds
        return f"[{x0:.1f}..{x1:.1f}, {y0:.1f}..{y1:.1f}, {z0:.1f}..{z1:.1f}]"


def _atomic_json(path: Path, value: object) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value))
    temporary.replace(path)


def _crop_overlap_region(a: Any, b: Any, *, force: bool = False) -> tuple[Any, Any]:
    """Keep exact BREP geometry around the only region that can overlap.

    A distance search between a many-face frame and a gear can exhaust the pair
    deadline while examining remote faces. Intersecting with a padded box first
    preserves every possible common point; it is not a mesh approximation.
    Padding keeps crop boundaries away from the original overlap boundaries.
    """
    if not force and len(a.Faces) * len(b.Faces) < 20000:
        return a, b
    import FreeCAD as App
    import Part

    aa, bb = a.BoundBox, b.BoundBox
    pad = 0.1
    lo = (max(aa.XMin, bb.XMin) - pad, max(aa.YMin, bb.YMin) - pad, max(aa.ZMin, bb.ZMin) - pad)
    hi = (min(aa.XMax, bb.XMax) + pad, min(aa.YMax, bb.YMax) + pad, min(aa.ZMax, bb.ZMax) + pad)
    if any(top <= bottom for bottom, top in zip(lo, hi)):
        return a, b  # Caller already rejects disjoint bounding boxes.
    tool = Part.makeBox(*(top - bottom for bottom, top in zip(lo, hi)), App.Vector(*lo))

    def clip(shape, box):
        inside = (lo[0] <= box.XMin and hi[0] >= box.XMax
                  and lo[1] <= box.YMin and hi[1] >= box.YMax
                  and lo[2] <= box.ZMin and hi[2] >= box.ZMax)
        return shape if inside else shape.common(tool)

    return clip(a, aa), clip(b, bb)


def _validated_volume(value: float) -> float:
    """A negative Boolean volume is a kernel failure, never clearance."""
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Geometry kernel returned a non-finite volume")
    if value < -1e-6:
        raise ValueError(f"Geometry kernel returned a negative intersection volume: {value}")
    return max(0.0, value)


def _intersection(a: Any, b: Any) -> Any:
    """Resolve distance failures with an exact Boolean, never with 'clear'."""
    # OCCT can return a non-null empty compound when clipping a hollow part to
    # a box lying entirely inside its opening. Distance has no extrema there.
    if a.isNull() or b.isNull() or not a.Vertexes or not b.Vertexes:
        return None
    if a.ShapeType != "Solid" or b.ShapeType != "Solid":
        # OCCT's distance containment shortcut does not reliably apply to
        # compound wrappers. A solid fully inside a wrapped solid can have a
        # positive *surface* distance despite positive material intersection.
        # Mixed compounds can contain one component while another lies outside
        # the other shape's bounding box, so a nested-box test is insufficient.
        common = a.common(b)
    else:
        try:
            distance = a.distToShape(b)[0]
        except Exception:
            # An exact Boolean may still succeed when distance has no extrema.
            common = a.common(b)
        else:
            if not math.isfinite(distance):
                raise ValueError("Geometry kernel returned a non-finite distance")
            if distance > 0.05:
                return None
            common = a.common(b)
    if not common.isNull() and not common.isValid():
        raise ValueError("Geometry kernel returned an invalid intersection")
    return common


def _worker(root: Path, cpu: int) -> None:
    # Affinity is set before importing Part so its native worker threads inherit it.
    if cpu >= 0 and hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {cpu})
    import Part

    manifest = json.loads((root / "shapes.json").read_text())
    cache: dict[str, Any] = {}

    def load(name: str) -> Any:
        if name not in cache:
            shape = Part.Shape()
            shape.importBrep(str(root / manifest[name]))
            cache[name] = shape
        return cache[name]

    while True:
        claim = None
        for candidate in sorted((root / "pending").glob("*.json")):
            claim = root / "running" / candidate.name
            try:
                candidate.rename(claim)
                break
            except FileNotFoundError:
                claim = None
        if claim is None:
            return
        task = json.loads(claim.read_text())
        started = time.monotonic()
        _atomic_json(root / f"worker-{os.getpid()}.json", {
            "pair": task["pair"], "started": started,
        })
        result: dict[str, Any] = {"pid": os.getpid(), "cpu": cpu, "volume": 0.0, "bounds": None}
        try:
            a, b = (load(name) for name in task["pair"])
            # Preserve the original test's geometry and 0.05 mm distance threshold.
            if a.BoundBox.intersect(b.BoundBox):
                a, b = _crop_overlap_region(a, b)
                common = _intersection(a, b)
                if common is not None:
                    result["volume"] = _validated_volume(common.Volume)
                    if not common.isNull():
                        box = common.BoundBox
                        result["bounds"] = [box.XMin, box.XMax, box.YMin, box.YMax, box.ZMin, box.ZMax]
        except Exception as error:
            result["error"] = f"{type(error).__name__}: {error}"
        result["seconds"] = time.monotonic() - started
        _atomic_json(root / "done" / claim.name, result)
        claim.unlink()
        (root / f"worker-{os.getpid()}.json").unlink(missing_ok=True)


def _worker_count(requested: int | None, candidates: int, cores: Sequence[int]) -> int:
    count = requested if requested is not None else int(os.environ.get("CAD_COLLISION_WORKERS", len(cores)))
    if count < 1:
        raise ValueError("CAD_COLLISION_WORKERS must be positive")
    # Leave room for the parent, the OS and another remote job. Shape caches are
    # private to workers, so more processes must also fit the available memory.
    try:
        memory = {line.split(":")[0]: int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()}
        rss = next(int(line.split()[1]) for line in Path("/proc/self/status").read_text().splitlines() if line.startswith("VmRSS:"))
        budget = max(1, (memory["MemAvailable"] - 1024 * 1024) // max(512 * 1024, 2 * rss))
        count = min(count, budget)
    except (OSError, StopIteration, KeyError):
        pass
    return min(count, candidates, len(cores))


def check_pairs(
    shapes: Mapping[str, Any],
    pairs: Sequence[tuple[str, str]],
    *,
    workers: int | None = None,
    pair_timeout: float | None = None,
    log: Callable[[str], None] = print,
) -> list[CollisionResult]:
    """Return results in input order; worker failures/timeouts fail the whole batch.

    Export once on the caller thread. Children see only BREP snapshots, never the
    live FreeCAD document. The caller may continue editing/saving after this returns.
    CAD_COLLISION_WORKERS and CAD_COLLISION_PAIR_TIMEOUT override automatic sizing
    and the default 300-second per-pair deadline. No partial batch is reported clear.
    """
    limit = pair_timeout if pair_timeout is not None else float(os.environ.get("CAD_COLLISION_PAIR_TIMEOUT", "300"))
    if not math.isfinite(limit) or limit <= 0:
        raise ValueError("Collision pair timeout must be positive")
    results: dict[int, CollisionResult] = {}
    candidates: list[tuple[int, tuple[str, str]]] = []
    for index, pair in enumerate(pairs):
        a, b = (shapes[name] for name in pair)
        if a is None or b is None or a.isNull() or b.isNull() or not a.Vertexes or not b.Vertexes:
            raise ValueError(f"Cannot check missing/null/empty shape in {pair}")
        if a.BoundBox.intersect(b.BoundBox):
            candidates.append((index, pair))
        else:
            results[index] = CollisionResult(0.0, None, 0, 0.0)
    if not candidates:
        return [results[index] for index in range(len(pairs))]
    cores = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else list(range(os.cpu_count() or 1))
    count = _worker_count(workers, len(candidates), cores)
    executable = Path(sys.executable).with_name("FreeCADCmd")
    if not executable.is_file():
        executable = Path(shutil.which("FreeCADCmd") or "/app/freecad/bin/FreeCADCmd")
    if not executable.is_file():
        raise RuntimeError("Cannot find FreeCADCmd for collision workers")
    log(f"Collision batch: {len(pairs)} pairs, {len(results)} bounding-box rejects, {count} worker processes")
    started = time.monotonic()
    # FreeCAD Flatpak can access HOME; do not put snapshots under /tmp.
    # The shared runner supplies a private HOME to every job. Keep transient
    # claims/BREPs here so fetching live artifacts does not race deleted files.
    scratch = Path.home() / ".cache" / "cad-collisions"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="collision-", dir=scratch) as directory:
        root = Path(directory)
        for folder in ("pending", "running", "done"):
            (root / folder).mkdir()
        names = sorted({name for _, pair in candidates for name in pair})
        manifest = {name: f"shape-{index}.brep" for index, name in enumerate(names)}
        for name, filename in manifest.items():
            shapes[name].exportBrep(str(root / filename))
        _atomic_json(root / "shapes.json", manifest)
        for index, pair in candidates:
            _atomic_json(root / "pending" / f"{index:06d}.json", {"pair": pair})
        processes: list[subprocess.Popen] = []
        handles = []
        try:
            for cpu in cores[:count]:
                output = (root / f"cpu-{cpu}.log").open("w")
                handles.append(output)
                process = subprocess.Popen([str(executable)], stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT, text=True)
                processes.append(process)
                assigned_cpu = cpu if count > 1 else -1
                code = f"import runpy; runpy.run_path({str(Path(__file__).resolve())!r})['_worker'](__import__('pathlib').Path({str(root)!r}), {assigned_cpu})"
                process.stdin.write(code + "; __import__('os')._exit(0)\n")
                process.stdin.close()
            launched = time.monotonic()
            last_report = launched
            has_started = False
            tail_released = count == 1
            while len(results) < len(pairs):
                for path in (root / "done").glob("*.json"):
                    index = int(path.stem)
                    if index in results:
                        continue
                    item = json.loads(path.read_text())
                    has_started = True
                    if "error" in item:
                        raise RuntimeError(f"Collision check {pairs[index]} failed: {item['error']}")
                    volume = _validated_volume(item["volume"])
                    results[index] = CollisionResult(volume, tuple(item["bounds"]) if item["bounds"] is not None else None, item["pid"], item["seconds"], item["cpu"])
                for path in root.glob("worker-*.json"):
                    has_started = True
                    try:
                        state = json.loads(path.read_text())
                    except FileNotFoundError:
                        continue
                    if time.monotonic() - state["started"] > limit:
                        raise TimeoutError(f"Collision pair {state['pair']} exceeded {limit:g}s; batch is incomplete")
                if all(process.poll() is not None for process in processes) and len(results) < len(pairs):
                    if any(int(path.stem) not in results for path in (root / "done").glob("*.json")):
                        continue
                    diagnostics = "\n".join(path.read_text()[-2000:] for path in root.glob("cpu-*.log"))
                    raise RuntimeError(f"Collision workers exited before completing the batch:\n{diagnostics}")
                live = [process for process in processes if process.poll() is None]
                if not tail_released and len(live) == 1 and hasattr(os, "sched_setaffinity"):
                    # A last expensive pair must not stay pinned while CPUs sit idle.
                    # Existing native OCCT threads can use the freed CPUs where its
                    # algorithm supports parallelism; unsplittable work remains serial.
                    for thread in Path(f"/proc/{live[0].pid}/task").glob("*"):
                        try:
                            os.sched_setaffinity(int(thread.name), set(cores))
                        except ProcessLookupError:
                            pass
                    tail_released = True
                if not has_started and time.monotonic() - launched > 60:
                    raise TimeoutError("FreeCAD collision workers did not start within 60s")
                if time.monotonic() - last_report >= 5:
                    log(f"Collision progress: {len(results)}/{len(pairs)} complete ({time.monotonic() - started:.1f}s)")
                    last_report = time.monotonic()
                time.sleep(0.05)
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.wait()
            for handle in handles:
                handle.close()
    log(f"Collision batch finished: {len(pairs)} pairs in {time.monotonic() - started:.2f}s")
    return [results[index] for index in range(len(pairs))]
