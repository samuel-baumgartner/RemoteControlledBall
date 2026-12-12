"""FreeCAD integration checks. Run on AWS with remote-work cad, no GUI required."""
from pathlib import Path
import hashlib
import json
import math
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

import FreeCAD as App
import Part

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parallel_collision as collision


def exact_overlap(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


class CollisionTests(unittest.TestCase):
    def test_real_v7_capture_fixture_is_positive_or_explicitly_failed(self):
        fixture = Path(__file__).resolve().parent / 'fixtures/v7_negative_common_fixture.zip'
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            shapes = {}
            with zipfile.ZipFile(fixture) as archive:
                provenance = json.loads(archive.read('provenance.json'))
                for filename, digest in provenance['files'].items():
                    content = archive.read(filename)
                    self.assertEqual(hashlib.sha256(content).hexdigest(), digest)
                    path = Path(directory)/filename
                    path.write_bytes(content)
                    shape = Part.Shape(); shape.importBrep(str(path))
                    self.assertTrue(shape.isValid())
                    self.assertGreater(shape.Volume, 0)
                    shapes[filename] = shape
            names = list(provenance['files'])
            # The same exact inputs can return a correct raw Boolean and an
            # impossible signed volume after worker cropping/context changes.
            # A fixed kernel may return the correct contact. Neither zero nor
            # a negative "clear" result is an acceptable regression outcome.
            try:
                result = collision.check_pairs(shapes, [tuple(names)], workers=1)[0]
            except RuntimeError as error:
                self.assertIn('negative intersection volume', str(error))
                print('V7_CAPTURE_FIXTURE_EXPLICIT_KERNEL_FAILURE', flush=True)
            else:
                self.assertAlmostEqual(result.volume, provenance['serial_common_mm3'], places=6)
                print('V7_CAPTURE_FIXTURE_CORRECT_POSITIVE_CONTACT', flush=True)

    def test_impossible_signed_or_nonfinite_volume_is_not_clearance(self):
        for value in (-48.158, -0.001, float('nan'), float('inf'), -float('inf')):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, 'volume'):
                    collision._validated_volume(value)
        self.assertEqual(collision._validated_volume(-1e-8), 0.0)
        self.assertEqual(collision._validated_volume(8.0), 8.0)

    def test_negative_worker_result_fails_batch_and_cleans_workers(self):
        # Simulate the invalid signed Boolean that the real V7 hub exposed.
        # It must fail even if another process writes a well-formed result file.
        original = collision._atomic_json
        def write_negative_result(path, value):
            if path.parent.name == 'pending':
                original(path.parent.parent/'done'/path.name,
                         {'pid': 0, 'cpu': -1, 'volume': -48.158,
                          'bounds': None, 'seconds': 0.0})
            return original(path, value)
        shape = Part.makeBox(1, 1, 1)
        processes = []
        original_popen = collision.subprocess.Popen
        def track_worker(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            processes.append(process)
            return process
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            executable = Path(directory) / 'FreeCADCmd'
            executable.write_text('#!/usr/bin/env python3\nimport sys,time\nsys.stdin.read()\ntime.sleep(30)\n')
            executable.chmod(0o755)
            with patch.object(sys, 'executable', str(Path(directory)/'FreeCAD')):
                with patch.object(collision, '_atomic_json', write_negative_result):
                    with patch.object(collision.subprocess, 'Popen', track_worker):
                        with self.assertRaisesRegex(ValueError, 'negative intersection volume'):
                            collision.check_pairs({'a': shape}, [('a', 'a')], workers=1)
        self.assertTrue(processes)
        self.assertTrue(all(process.poll() is not None for process in processes))

    def test_real_v8_compound_containment_cannot_be_reported_clear(self):
        fixture = Path(__file__).resolve().parent / "fixtures/v8_compound_containment.zip"
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            shapes = {}
            with zipfile.ZipFile(fixture) as archive:
                provenance = json.loads(archive.read("provenance.json"))
                for name in ("case_minus90", "envelope"):
                    filename = name + ".brep"
                    content = archive.read(filename)
                    self.assertEqual(hashlib.sha256(content).hexdigest(), provenance["brep_sha256"][filename])
                    path = Path(directory) / filename
                    path.write_bytes(content)
                    shape = Part.Shape()
                    shape.importBrep(str(path))
                    shapes[name] = shape
            a, b = shapes["case_minus90"], shapes["envelope"]
            self.assertGreater(a.distToShape(b)[0], 0.05)
            self.assertAlmostEqual(a.cut(b).Volume, 0, places=6)
            result = collision.check_pairs(shapes, [("case_minus90", "envelope")], workers=1)[0]
            self.assertAlmostEqual(result.volume, provenance["expected_common_volume_mm3"], places=6)
            self.assertAlmostEqual(result.volume, a.common(b).Volume, places=6)

    def test_compound_containment_uses_actual_material_volume(self):
        outer = Part.makeBox(10, 10, 10)
        inner = Part.makeBox(2, 2, 2, App.Vector(2, 2, 2))
        far = Part.makeBox(2, 2, 2, App.Vector(20, 20, 20))
        shapes = {"outer": outer, "inner": inner,
                  "outer_wrapper": Part.makeCompound([outer]),
                  "inner_wrapper": Part.makeCompound([inner]),
                  "mixed": Part.makeCompound([inner, far])}
        pairs = [("outer", "inner_wrapper"), ("outer_wrapper", "inner"),
                 ("outer_wrapper", "inner_wrapper"), ("outer", "mixed")]
        for pair, result in zip(pairs, collision.check_pairs(shapes, pairs, workers=2)):
            self.assertAlmostEqual(result.volume, 8.0, places=7, msg=str(pair))

    def test_real_v8_frame_ws_gear_cropped_distance_regression(self):
        fixture = Path(__file__).resolve().parent / "fixtures/v8_crop_distance_failure.zip"
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            shapes = {}
            with zipfile.ZipFile(fixture) as archive:
                for name in ("PendulumFrame", "WSGearPrint"):
                    path = Path(directory) / (name + ".brep")
                    path.write_bytes(archive.read(name + ".Shape.brp"))
                    shape = Part.Shape()
                    shape.importBrep(str(path))
                    shapes[name] = shape
            a, b = (shapes[name] for name in ("PendulumFrame", "WSGearPrint"))
            expected = a.common(b).Volume
            result = collision.check_pairs(shapes, [("PendulumFrame", "WSGearPrint")], workers=1)[0]
            self.assertAlmostEqual(result.volume, expected, places=7)

    def test_empty_cropped_compound_and_exact_distance_fallback(self):
        empty = Part.makeCompound([])
        box = Part.makeBox(2, 2, 2)
        self.assertIsNone(collision._intersection(empty, box))

        class FailedDistance:
            def __getattr__(self, name):
                return getattr(box, name)

            def distToShape(self, other):
                raise RuntimeError("No extrema")

        self.assertAlmostEqual(collision._intersection(FailedDistance(), box).Volume, 8, places=7)

        class FailedBoolean(FailedDistance):
            def common(self, other):
                raise RuntimeError("Boolean failed")

        with self.assertRaisesRegex(RuntimeError, "Boolean failed"):
            collision._intersection(FailedBoolean(), box)

    def test_exact_crop_preserves_intersection_volume_and_bounds(self):
        frame = Part.makeBox(40, 35, 20).cut(Part.makeCylinder(7, 30, App.Vector(20, 15, -5)))
        fixtures = [
            Part.makeCylinder(10, 6, App.Vector(20, 15, 5)),
            Part.makeBox(5, 5, 5, App.Vector(35, 0, 0)),
            Part.makeBox(5, 5, 5, App.Vector(40, 0, 0)),
            Part.makeCylinder(6.99, 6, App.Vector(20, 15, 5)),
        ]
        for other in fixtures:
            a, b = collision._crop_overlap_region(frame, other, force=True)
            expected = frame.common(other)
            actual = Part.Shape() if a.isNull() or b.isNull() else a.common(b)
            self.assertAlmostEqual(actual.Volume, expected.Volume, places=7)
            if expected.Volume > 1e-7:
                self.assertAlmostEqual(actual.cut(expected).Volume + expected.cut(actual).Volume, 0, places=7)

    def test_script_import_keeps_document_work_out_of_workers(self):
        script_dir = Path(__file__).resolve().parent.parent
        sys.path.insert(0, str(script_dir))
        import _v7_shell
        self.assertIs(_v7_shell.check_pairs, collision.check_pairs)

    def test_known_volumes_and_serial_parity(self):
        shapes = {
            "base": Part.makeBox(10, 10, 10),
            "overlap": Part.makeBox(10, 10, 10, App.Vector(5, 0, 0)),
            "nested": Part.makeBox(2, 2, 2, App.Vector(1, 1, 1)),
            "touch": Part.makeBox(10, 10, 10, App.Vector(10, 0, 0)),
            "far": Part.makeBox(1, 1, 1, App.Vector(30, 0, 0)),
        }
        pairs = [("base", name) for name in ("overlap", "nested", "touch", "far")]
        parallel = collision.check_pairs(shapes, pairs, workers=4)
        for result, expected, pair in zip(parallel, (500, 8, 0, 0), pairs):
            self.assertAlmostEqual(result.volume, expected, places=7)
            self.assertAlmostEqual(result.volume, exact_overlap(*(shapes[name] for name in pair)), places=7)
        self.assertEqual(parallel[0].bounds, (5, 10, 0, 10, 0, 10))
        self.assertEqual(parallel[-1].pid, 0)  # Bounding-box rejection starts no CAD worker.

    def test_curved_geometry_uses_multiple_workers_without_changing_results(self):
        plate = Part.makeBox(30, 30, 5)
        for x in (5, 15, 25):
            for y in (5, 15, 25):
                plate = plate.cut(Part.makeCylinder(2.5, 7, App.Vector(x, y, -1)))
        shapes = {"plate": plate}
        for index in range(8):
            shape = Part.makeCylinder(6, 9, App.Vector(3 + index * 3, 15, -2))
            shape.rotate(App.Vector(15, 15, 0), App.Vector(0, 1, 0), index * 3)
            shapes[str(index)] = shape
        pairs = [("plate", str(index)) for _ in range(8) for index in range(8)]
        start = time.monotonic()
        serial = collision.check_pairs(shapes, pairs, workers=1)
        serial_seconds = time.monotonic() - start
        start = time.monotonic()
        parallel = collision.check_pairs(shapes, pairs, workers=4)
        parallel_seconds = time.monotonic() - start
        for a, b in zip(serial, parallel):
            self.assertTrue(math.isclose(a.volume, b.volume, abs_tol=1e-7, rel_tol=1e-9))
            for left, right in zip(a.bounds or (), b.bounds or ()):
                self.assertAlmostEqual(left, right, places=6)
        cpus = {item.cpu for item in parallel if item.pid}
        pids = {item.pid for item in parallel if item.pid}
        self.assertGreater(len(pids), 1)
        self.assertGreater(len(cpus), 1)
        print(f"PARALLEL_CAD_PARITY_OK workers={len(pids)} CPUs={sorted(cpus)} serial={serial_seconds:.2f}s parallel={parallel_seconds:.2f}s", flush=True)

    def test_missing_geometry_cannot_be_reported_clear(self):
        with self.assertRaises(ValueError):
            collision.check_pairs({"a": Part.Shape()}, [("a", "a")])
        with self.assertRaises(ValueError):
            collision.check_pairs({"a": Part.makeCompound([])}, [("a", "a")])

    def test_timeout_stops_owned_workers_and_fails_the_batch(self):
        plate = Part.makeBox(30, 30, 5)
        for x in (5, 15, 25):
            plate = plate.cut(Part.makeCylinder(2.5, 7, App.Vector(x, 15, -1)))
        shapes = {"plate": plate, "tool": Part.makeCylinder(6, 9, App.Vector(8, 15, -2))}
        launched = []
        popen = collision.subprocess.Popen

        def track(*args, **kwargs):
            process = popen(*args, **kwargs)
            launched.append(process)
            return process

        with patch.object(collision.subprocess, "Popen", side_effect=track):
            with self.assertRaises(TimeoutError):
                collision.check_pairs(shapes, [("plate", "tool")] * 128, workers=2, pair_timeout=1e-9)
        self.assertTrue(launched)
        self.assertTrue(all(process.poll() is not None for process in launched))

    def test_real_saved_cad_geometry_matches_serial(self):
        configured = os.environ.get("CAD_COLLISION_FIXTURE")
        fixture = Path(configured) if configured else Path(__file__).resolve().parent.parent / "Ball_v7.FCStd"
        if not fixture.is_file():
            self.skipTest("Set CAD_COLLISION_FIXTURE to a saved Ball_v7.FCStd")
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            shapes = {}
            with zipfile.ZipFile(fixture) as archive:
                for name in ("MainMotor", "SideMotorR", "PoleBearingR"):
                    path = Path(directory) / f"{name}.brep"
                    path.write_bytes(archive.read(f"{name}.Shape.brp"))
                    shape = Part.Shape()
                    shape.importBrep(str(path))
                    shapes[name] = shape
                    moved = shape.copy()
                    moved.translate(App.Vector(0.5, 0.5, 0.5))
                    shapes[name + "_offset"] = moved
            pairs = [(name, name + "_offset") for _ in range(3) for name in ("MainMotor", "SideMotorR", "PoleBearingR")]
            serial = collision.check_pairs(shapes, pairs, workers=1, pair_timeout=30)
            parallel = collision.check_pairs(shapes, pairs, workers=4, pair_timeout=30)
            for a, b in zip(serial, parallel):
                self.assertTrue(math.isclose(a.volume, b.volume, rel_tol=1e-9, abs_tol=1e-7))
                self.assertEqual(len(a.bounds or ()), len(b.bounds or ()))
                for left, right in zip(a.bounds or (), b.bounds or ()):
                    self.assertAlmostEqual(left, right, places=6)
            for name in ("MainMotor", "SideMotorR", "PoleBearingR"):
                a, b = collision._crop_overlap_region(shapes[name], shapes[name + "_offset"], force=True)
                self.assertAlmostEqual(a.common(b).Volume, shapes[name].common(shapes[name + "_offset"]).Volume, places=7)
            print(f"REAL_CAD_PARITY_OK file={fixture.name} pairs={len(pairs)}", flush=True)

    def test_dead_workers_cannot_be_reported_clear(self):
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            executable = Path(directory) / "FreeCADCmd"
            executable.write_text("#!/bin/sh\ncat >/dev/null\nexit 9\n")
            executable.chmod(0o755)
            shape = Part.makeBox(1, 1, 1)
            with patch.object(sys, "executable", str(Path(directory) / "FreeCAD")):
                with self.assertRaisesRegex(RuntimeError, "workers exited"):
                    collision.check_pairs({"a": shape}, [("a", "a")], workers=1)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(CollisionTests)
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful():
    raise SystemExit(1)
print("PARALLEL_CAD_TESTS_OK", flush=True)
