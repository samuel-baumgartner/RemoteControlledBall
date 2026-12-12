"""Verify the new inward hinge with actual Qt sliders on an isolated display."""
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import traceback

import FreeCAD as App
import FreeCADGui as Gui

try:
    from PySide6 import QtCore, QtWidgets
except ImportError:
    from PySide2 import QtCore, QtWidgets


out = Path(os.environ["SPATIAL_SLIDER_OUTPUT"])
model = Path(os.environ["SPATIAL_SLIDER_MODEL"])
macro = Path(os.environ["SPATIAL_SLIDER_MACRO"])
out.mkdir(parents=True, exist_ok=True)
report = {"passed": False}


def settle():
    loop = QtCore.QEventLoop()
    QtCore.QTimer.singleShot(90, loop.quit)
    (getattr(loop, "exec", None) or loop.exec_)()
    Gui.updateGui()


def placement(doc, name):
    return list(doc.getObject(name).getGlobalPlacement().toMatrix().A)


def tip(doc, side):
    reference = getattr(doc.getObject("Motion"), "TipPoint" + side)
    return doc.getObject("Compact_fore_" + side).getGlobalPlacement().multVec(reference)


def attached_to(obj, frame):
    parent = obj.getParentGeoFeatureGroup()
    while parent is not None:
        if parent.Name == frame.Name:
            return True
        parent = parent.getParentGeoFeatureGroup()
    return False


def verify_expressions(doc, namespace):
    for name in namespace["moving_names"](doc):
        obj = doc.getObject(name)
        expression = next(e for prop, e in obj.ExpressionEngine if prop.lstrip(".") == "Placement")
        expected = list(obj.evalExpression(expression).toMatrix().A)
        actual = list(obj.Placement.toMatrix().A)
        assert all(abs(a-b) < 1e-7 for a,b in zip(actual, expected)), name


def main():
    original_hash = hashlib.sha256(model.read_bytes()).hexdigest()
    forbidden = {"recompute", "common", "distToShape", "fuse", "cut", "isValid"}
    tree = ast.parse(macro.read_text())
    assert not [n.func.attr for n in ast.walk(tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in forbidden]
    namespace = runpy.run_path(str(macro))
    doc = App.openDocument(str(model))
    assert namespace["spatial"](doc)
    panel = namespace["show_panel"](doc)
    motion = doc.getObject("Motion")
    drive_present = bool(namespace["driven_names"](doc))
    if os.environ.get("SPATIAL_REQUIRE_DRIVE") == "1":
        assert drive_present, "No modeled motor-output parts"
        assert "UNPOWERED" not in getattr(motion, "DriveStatus", "UNPOWERED").upper()
        frame = doc.getObject("GArmR").getParentGeoFeatureGroup()
        assert frame is not None and frame.Name == "Pendulum"
        names = set(namespace["moving_names"](doc))
        handled = set(names)
        for obj in doc.Objects:
            for prop, expression in getattr(obj, "ExpressionEngine", ()):
                if prop.lstrip(".") == "Placement" and any(
                    token in expression for token in ("elbow_pitch", "elbow_fold", "root_drive", "fold_drive")
                ):
                    assert obj.Name in handled, "Slider omits angle-dependent component: " + obj.Name
        for side in ("R", "L"):
            names.update(getattr(motion, "ShoulderParts"+side, ()))
            names.add("GElbow"+side)
        assert all(attached_to(doc.getObject(name), frame) for name in names), "Detached chassis component"
    def motor_commands():
        return {stem+s: namespace["degrees"](getattr(motion, stem+s))
                for stem in ("root_drive_", "fold_drive_") for s in ("r", "l")} if drive_present else {}
    settle()
    assert panel.isVisible() and len(panel.findChildren(QtWidgets.QSlider)) == 2
    for side in ("R", "L"):
        a = getattr(motion, "Joint1Axis" + side)
        b = getattr(motion, "Joint2Axis" + side)
        assert abs(a.x) < 1e-7 and abs(a.dot(b)) < 1e-7
        assert abs(a.Length - 1) < 1e-7 and abs(b.Length - 1) < 1e-7
    fixed_names = ("GArmR", "GArmL", "GArmGearR", "GArmGearL", "GSideExtR", "GSideExtL")
    fixed = {name: placement(doc, name) for name in fixed_names}
    shoulder = [float(getattr(motion, "arm_angle_"+s).Value) for s in ("r", "l")]
    for control in panel.sliders.values():
        control.setValue(0)
    panel.apply_pending()
    neutral = {s: tip(doc, s) for s in ("R", "L")}
    commands_neutral = motor_commands()
    panel.sliders["elbow"].setValue(panel.sliders["elbow"].maximum())
    settle()
    assert panel.last_error is None, panel.last_error
    closed = {s: tip(doc, s) for s in ("R", "L")}
    commands_closed = motor_commands()
    if drive_present:
        for s in ("r", "l"):
            assert abs(commands_closed["root_drive_"+s]-commands_neutral["root_drive_"+s]) > 1e-5
            assert abs(commands_closed["fold_drive_"+s]-commands_neutral["fold_drive_"+s]) < 1e-7
    assert closed["R"].x < neutral["R"].x - 10
    assert closed["L"].x > neutral["L"].x + 10
    assert closed["R"].x - closed["L"].x < neutral["R"].x - neutral["L"].x
    verify_expressions(doc, namespace)
    root_before = {name: placement(doc, name) for side in ("R", "L")
                   for name in namespace["component_groups"](doc, side)[0]}
    fore_before = {s: placement(doc, "Compact_fore_"+s) for s in ("R", "L")}
    panel.sliders["forearm"].setValue(panel.sliders["forearm"].minimum())
    settle()
    assert panel.last_error is None, panel.last_error
    assert all(placement(doc, name) == p for name,p in root_before.items())
    assert all(placement(doc, "Compact_fore_"+s) != fore_before[s] for s in ("R", "L"))
    if drive_present:
        commands_folded = motor_commands()
        for s in ("r", "l"):
            assert abs(commands_folded["root_drive_"+s]-commands_closed["root_drive_"+s]) < 1e-7
            assert abs(commands_folded["fold_drive_"+s]-commands_closed["fold_drive_"+s]) > 1e-5
    verify_expressions(doc, namespace)
    calls = []
    def profile(frame, event, arg):
        if event == "c_call" and getattr(arg, "__name__", "") in forbidden:
            calls.append(arg.__name__)
    sys.setprofile(profile)
    try:
        maximum = panel.sliders["elbow"].maximum()
        for raw in range(1, maximum+1):
            panel.sliders["elbow"].setValue(raw)
        settle()
        for index in range(15):
            panel.sliders["elbow"].setValue(round(maximum * index / 14))
            panel.sliders["forearm"].setValue(round(panel.sliders["forearm"].maximum() * index / 14))
            panel.apply_pending()
    finally:
        sys.setprofile(None)
    assert calls == [] and panel.error_count == 0, (calls, panel.last_error)
    assert all(placement(doc, name) == p for name,p in fixed.items())
    assert [float(getattr(motion, "arm_angle_"+s).Value) for s in ("r", "l")] == shoulder
    verify_expressions(doc, namespace)
    Gui.getMainWindow().resize(1400, 950)
    view = Gui.getDocument(doc.Name).activeView()
    view.viewAxonometric()
    view.fitAll()
    import re
    camera = re.sub(r"(?m)^(\s*nearDistance)\s+[^\n]+", r"\g<1> 0.1", view.getCamera())
    view.setCamera(re.sub(r"(?m)^(\s*farDistance)\s+[^\n]+", r"\g<1> 5000", camera))
    settle()
    Gui.getMainWindow().grab().save(str(out / "spatial_sliders.png"))
    duration = list(panel.update_durations_ms)
    panel.sliders["elbow"].setValue(0)
    panel.sliders["forearm"].setValue(0)
    panel.apply_pending()
    doc_name = str(doc.Name)
    rival = App.newDocument("OtherElbowModel")
    rival_motion = rival.addObject("App::FeaturePython", "Motion")
    for stem in ("elbow_pitch_", "elbow_fold_"):
        for side in ("r", "l"):
            rival_motion.addProperty("App::PropertyAngle", stem+side)
    panel.sliders["elbow"].setValue(100)
    App.closeDocument(doc_name)
    settle()
    assert not panel.pending and not panel.timer.isActive() and panel.error_count == 0
    assert panel.doc is None and all(not s.isEnabled() for s in panel.sliders.values())
    doc = App.openDocument(str(model))
    settle()
    assert panel.doc is doc and all(s.isEnabled() for s in panel.sliders.values())
    panel.sliders["elbow"].setValue(100)
    settle()
    assert panel.error_count == 0 and panel.last_error is None
    verify_expressions(doc, namespace)
    assert hashlib.sha256(model.read_bytes()).hexdigest() == original_hash
    report.update(passed=True, elbow_closes_inward_x=True, orthogonal_joint_axes=True,
                  neutral_tips={s:list(neutral[s]) for s in neutral},
                  closed_tips={s:list(closed[s]) for s in closed},
                  forearm_independent=True, shoulder_and_arm_gears_unchanged=True,
                  saved_expressions_match=True, forbidden_calls=calls,
                  modeled_drive_present=drive_present, independent_motor_commands=drive_present,
                  closed_and_reopened_safe=True, model_not_saved=True,
                  closed_with_other_model_safe=True,
                  max_update_ms_remote=max(duration), median_update_ms_remote=sorted(duration)[len(duration)//2])


try:
    main()
except Exception:
    report["error"] = traceback.format_exc()
(out / "verification.json").write_text(json.dumps(report, indent=2)+"\n")
print(json.dumps(report), flush=True)
os._exit(0 if report["passed"] else 1)
