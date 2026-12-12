"""Lightweight regression tests for V7 proxy cache invalidation (no CAD kernel).

The actual Gen class is extracted from the candidate module. CAD geometry, GUI
serialization and first-open timing are checked separately on the AWS display.
"""
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest


class Shape:
    def __init__(self, marker=None, null=False):
        self.marker = marker
        self.null = null
        self.Placement = SimpleNamespace(isIdentity=lambda: True)

    def isNull(self):
        return self.null


class MotionCacheTests(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).resolve().parents[1] / 'generator' / 'ballgen7_functional.py'
        tree = ast.parse(source.read_text())
        node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Gen')
        self.calls = []

        def build(params):
            self.calls.append((params.width, params.swing))
            return Shape(self.calls[-1])

        namespace = {
            'BUILDERS': {k: build for k in ['MainBore', 'WSBore']},
            'P': lambda value: value, 'Part': None,
            '_GENERATOR_REVISION': 'this-source-revision', '_CACHE_SCHEMA': 1,
        }
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
        self.Gen = namespace['Gen']
        self.params = SimpleNamespace(arm_angle_r=0, arm_angle_l=0, chassis_angle=0,
                                      shell_angle=0, swing=0, width=60, ExpressionEngine=[])
        self.params.PropertiesList = list(vars(self.params))
        self.params.Document = SimpleNamespace(getObject=lambda name: None)
        self.obj = SimpleNamespace(Kind='MainBore', Params=self.params, Shape=Shape(null=True))
        self.proxy = self.Gen.__new__(self.Gen)
        self.proxy.execute(self.obj)

    def restore(self, state=None):
        if state is None:
            state = json.loads(json.dumps(self.proxy.dumps()))
        restored = self.Gen.__new__(self.Gen)
        restored.loads(state)
        return restored

    def test_side_angle_does_not_build_static_shape(self):
        self.params.arm_angle_r = 17
        self.proxy.execute(self.obj)
        self.assertEqual(len(self.calls), 1)

    def test_static_swing_does_not_build(self):
        self.params.swing = 20
        self.proxy.execute(self.obj)
        self.assertEqual(len(self.calls), 1)

    def test_dynamic_swing_builds_geometry(self):
        self.obj.Kind = 'WSBore'
        self.proxy.execute(self.obj)
        self.params.swing = 20
        self.proxy.execute(self.obj)
        self.assertEqual(self.obj.Shape.marker, (60, 20))
        self.assertEqual(len(self.calls), 3)

    def test_geometry_change_with_motion_builds(self):
        self.params.width = 61
        self.params.arm_angle_l = 30
        self.proxy.execute(self.obj)
        self.assertEqual(self.obj.Shape.marker, (61, 0))
        self.assertEqual(len(self.calls), 2)

    def test_manual_touch_with_same_controls_builds(self):
        self.proxy.execute(self.obj)
        self.assertEqual(len(self.calls), 2)

    def test_json_roundtrip_first_motion_skips_build(self):
        restored = self.restore()
        self.params.arm_angle_l = -14
        restored.execute(self.obj)
        self.assertEqual(len(self.calls), 1)

    def test_changed_geometry_after_save_invalidates(self):
        restored = self.restore()
        self.params.width = 65
        self.params.arm_angle_l = 15
        restored.execute(self.obj)
        self.assertEqual(self.obj.Shape.marker, (65, 0))

    def test_changed_source_revision_invalidates(self):
        state = self.proxy.dumps()
        state['revision'] = 'previous-code'
        restored = self.restore(state)
        self.params.arm_angle_r = 14
        restored.execute(self.obj)
        self.assertEqual(len(self.calls), 2)

    def test_unknown_schema_invalidates(self):
        state = self.proxy.dumps()
        state['schema'] = 100
        restored = self.restore(state)
        self.params.arm_angle_r = 14
        restored.execute(self.obj)
        self.assertEqual(len(self.calls), 2)

    def test_null_shape_always_rebuilds(self):
        restored = self.restore()
        self.obj.Shape = Shape(null=True)
        self.params.arm_angle_r = 5
        restored.execute(self.obj)
        self.assertFalse(self.obj.Shape.isNull())
        self.assertEqual(len(self.calls), 2)

    def motion_context(self):
        motion = SimpleNamespace(arm_angle_r=0, arm_angle_l=0, chassis_angle=0,
                                 shell_angle=0, swing=0)
        self.params.Document = SimpleNamespace(getObject=lambda name: motion if name == 'Motion' else None)
        return motion

    def test_motion_swing_updates_dynamic_signature_with_legacy_zero(self):
        motion = self.motion_context()
        self.obj.Kind = 'WSBore'
        self.proxy.execute(self.obj)
        motion.swing = 23
        self.proxy.execute(self.obj)
        self.assertEqual(self.params.swing, 0)
        self.assertEqual(len(self.calls), 3)

    def test_motion_side_angle_skips_dynamic_builder(self):
        motion = self.motion_context()
        self.obj.Kind = 'WSBore'
        self.proxy.execute(self.obj)
        motion.arm_angle_r = 17
        self.proxy.execute(self.obj)
        self.assertEqual(len(self.calls), 2)

    def test_motion_context_does_not_hide_geometry_edits(self):
        motion = self.motion_context()
        self.proxy.execute(self.obj)
        self.params.width = 61
        motion.arm_angle_r = 20
        self.proxy.execute(self.obj)
        self.assertEqual(self.obj.Shape.marker, (61, 0))
        self.assertEqual(len(self.calls), 3)

    def test_parameter_reader_prefers_motion_swing_and_preserves_dimensions(self):
        source = Path(__file__).resolve().parents[1] / 'generator' / 'ballgen7_functional.py'
        node = next(n for n in ast.parse(source.read_text()).body if isinstance(n, ast.ClassDef) and n.name == 'P')
        namespace = {'DEFAULTS': {}}
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
        motion = self.motion_context();motion.swing = SimpleNamespace(Value=24)
        wrapped = namespace['P'](self.params)
        self.assertEqual(wrapped.swing, 24)
        self.assertEqual(wrapped.width, 60)

    def test_legacy_state_always_builds_once(self):
        restored = self.Gen.__new__(self.Gen)
        restored.loads(None)
        self.params.arm_angle_r = 5
        restored.execute(self.obj)
        self.assertEqual(len(self.calls), 2)


if __name__ == '__main__':
    unittest.main()
