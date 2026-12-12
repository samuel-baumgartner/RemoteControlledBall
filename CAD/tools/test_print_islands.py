"""Analytic independent mesh cases for the actual-layer print audit."""
import unittest
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import trimesh
from check_print_islands import audit_mesh, main


def box(size, center):
    mesh = trimesh.creation.box(size)
    mesh.apply_translation(center)
    return mesh


class PrintIslandsTests(unittest.TestCase):
    def test_flat_open_c_key_has_no_floating_layers(self):
        outline = [(0, 0), (8, 0), (8, 2), (2, 2), (2, 8), (8, 8), (8, 10), (0, 10)]
        vertices = [[x, y, z] for z in (0, 2) for x, y in outline]
        triangles = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 7), (4, 5, 6), (4, 6, 7)]
        faces = [[c, b, a] for a, b, c in triangles] + [[a + 8, b + 8, c + 8] for a, b, c in triangles]
        for i in range(8):
            j = (i + 1) % 8
            faces += [[i, j, j + 8], [i, j + 8, i + 8]]
        result = audit_mesh(trimesh.Trimesh(vertices=vertices, faces=faces, process=True))
        self.assertTrue(result["support_free_geometry_candidate"])

    def test_floating_cone_tip_is_detected_despite_45_degree_flare(self):
        base = box([4, 4, 1], [0, 0, 0.5])
        cone = trimesh.creation.cone(radius=2, height=2, sections=48)
        # Cone's pointed tip begins at z=2; it widens downward in the factory
        # orientation, so invert it to widen as layer height increases.
        cone.apply_transform(trimesh.transformations.rotation_matrix(3.141592653589793, [1, 0, 0]))
        cone.apply_translation([10, 0, 4])
        result = audit_mesh(trimesh.util.concatenate([base, cone]))
        self.assertTrue(result["floating_islands"])

    def test_cone_growing_from_bed_is_not_a_floating_island(self):
        cone = trimesh.creation.cone(radius=2, height=2, sections=48)
        cone.apply_transform(trimesh.transformations.rotation_matrix(3.141592653589793, [1, 0, 0]))
        cone.apply_translation([0, 0, 2])
        result = audit_mesh(cone)
        self.assertFalse(result["floating_islands"])

    def test_attached_wide_shelf_reports_overhang_even_without_island(self):
        base = box([2, 2, 2], [0, 0, 1])
        shelf = box([8, 2, 1], [0, 0, 2.5])
        result = audit_mesh(trimesh.util.concatenate([base, shelf]))
        self.assertFalse(result["floating_islands"])
        self.assertTrue(result["overhangs_beyond_45_degrees"])

    def test_non_bed_or_open_mesh_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "not on the bed"):
            audit_mesh(box([2, 2, 2], [0, 0, 3]))
        mesh = box([2, 2, 2], [0, 0, 1])
        mesh.update_faces(range(len(mesh.faces) - 1))
        with self.assertRaisesRegex(ValueError, "watertight"):
            audit_mesh(mesh)

    def test_review_mode_never_labels_a_shelf_support_free(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "shelf.stl"
            report = Path(directory) / "report.json"
            trimesh.util.concatenate([box([2, 2, 2], [0, 0, 1]), box([8, 2, 1], [0, 0, 2.5])]).export(path)
            args = ["audit", str(path), "--output", str(report)]
            with patch.object(sys, "argv", args):
                main()
            result = json.loads(report.read_text())
            self.assertTrue(result["complete"])
            self.assertFalse(result["passed"])
            self.assertEqual(result["status"], "support_review_required")
            with patch.object(sys, "argv", [*args, "--require-support-free"]):
                with self.assertRaises(SystemExit):
                    main()


if __name__ == "__main__":
    unittest.main()
