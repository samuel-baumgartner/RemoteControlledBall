"""Lightweight declaration checks; no FreeCAD or geometry imports."""
import ast
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
SOURCE = Path(__file__).with_name("verify_motion_panel.py")
tree = ast.parse(SOURCE.read_text())
nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "part_contract"
         or isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in {"PRINTED", "HARDWARE"} for t in node.targets)]


class ModelContractTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.ns = {"ast": ast, "os": os, "ROOT": Path(self.directory.name)}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), "exec"), self.ns)
        self.printed = set(self.ns["PRINTED"]) - {"WSGearPrint"}
        self.hardware = set(self.ns["HARDWARE"])
        self.doc = SimpleNamespace(getObject=lambda name: SimpleNamespace(
            Proxy=type("Gen", (), {"__module__": "ballgen8_screwfree"})()))

    def write(self, printed=None, hardware=None, extra=""):
        path = self.ns["ROOT"] / "_v8_screwfree.py"
        path.write_text("PRINTED=" + repr(sorted(self.printed if printed is None else printed))
                        + "\nHARDWARE=" + repr(sorted(self.hardware if hardware is None else hardware)) + "\n" + extra)

    def test_direct_drive_has_no_required_intermediate_coupler(self):
        self.write(extra="PHYSICAL=PRINTED+HARDWARE\n")
        result = self.ns["part_contract"](self.doc, 8)
        self.assertNotIn("WSGearPrint", result["physical"])
        self.assertEqual(result["physical"], self.printed | self.hardware)

    def test_added_metal_fastener_is_rejected(self):
        self.write(hardware=self.hardware | {"GMainGrub"})
        with self.assertRaisesRegex(RuntimeError, "non-stock hardware"):
            self.ns["part_contract"](self.doc, 8)

    def test_missing_core_or_untyped_extra_cannot_disappear_from_checks(self):
        self.write(printed=self.printed - {"BatteryCase"})
        with self.assertRaisesRegex(RuntimeError, "Missing core"):
            self.ns["part_contract"](self.doc, 8)
        self.write(extra="PHYSICAL=" + repr(sorted(self.printed | self.hardware | {"HiddenExtra"})))
        with self.assertRaisesRegex(RuntimeError, "PHYSICAL differs"):
            self.ns["part_contract"](self.doc, 8)

    def test_explicit_screwfree_requirement_refuses_old_revision(self):
        doc = SimpleNamespace(getObject=lambda name: SimpleNamespace(
            Proxy=type("Gen", (), {"__module__": "ballgen8_functional"})()))
        (self.ns["ROOT"] / "_v8_functional.py").write_text("PHYSICAL=" + repr(list(self.ns["PRINTED"] + self.ns["HARDWARE"])))
        with patch.dict(os.environ, {"CAD_REQUIRE_SCREWFREE_PROXY": "1"}):
            with self.assertRaisesRegex(RuntimeError, "Expected the screw-free"):
                self.ns["part_contract"](doc, 8)


if __name__ == "__main__":
    unittest.main()
