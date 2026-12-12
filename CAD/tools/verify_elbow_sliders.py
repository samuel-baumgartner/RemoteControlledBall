"""Exercise the two real Qt sliders against the saved compact CAD, without saving.

Run in FreeCAD GUI on an isolated display; output is supplied by the caller.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import ast
import sys
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui

try:
    from PySide6 import QtCore, QtWidgets
except ImportError:
    from PySide2 import QtCore, QtWidgets


out = Path(os.environ["ELBOW_SLIDER_OUTPUT"])
out.mkdir(parents=True, exist_ok=True)
model = Path(os.environ["ELBOW_SLIDER_MODEL"])
macro = Path(os.environ["ELBOW_SLIDER_MACRO"])
report = {"passed": False}


def settle():
    loop = QtCore.QEventLoop()
    QtCore.QTimer.singleShot(90, loop.quit)
    (getattr(loop, "exec", None) or loop.exec_)()
    Gui.updateGui()


def matrix(doc, name):
    return list(doc.getObject(name).getGlobalPlacement().toMatrix().A)


def main():
    source = ast.parse(macro.read_text())
    forbidden = {"recompute", "common", "distToShape", "fuse", "cut", "isValid"}
    assert not [n.func.attr for n in ast.walk(source)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in forbidden]
    original_hash = hashlib.sha256(model.read_bytes()).hexdigest()
    doc = App.openDocument(str(model))
    namespace = runpy.run_path(str(macro))
    panel = namespace["show_panel"](doc)
    motion = doc.getObject("Motion")
    settle()
    assert panel.isVisible()
    active_views = [mdi.activeSubWindow() for mdi in Gui.getMainWindow().findChildren(QtWidgets.QMdiArea)
                    if mdi.activeSubWindow() is not None]
    assert any(w.widget().metaObject().className() == "Gui::View3DInventor"
               and w.windowTitle().startswith(doc.Label + " : ") for w in active_views)
    assert len(panel.findChildren(QtWidgets.QSlider)) == 2
    assert [panel.sliders[k].accessibleName() for k in ("elbow", "forearm")] == ["Elbow", "Forearm"]
    assert (panel.sliders["elbow"].minimum(), panel.sliders["elbow"].maximum()) == (0, 400)
    assert (panel.sliders["forearm"].minimum(), panel.sliders["forearm"].maximum()) == (-350, 350)
    unchanged = {n: matrix(doc, n) for n in ("GArmR", "GArmL", "GArmGearR", "GArmGearL", "GSideExtR", "GSideExtL")}
    shoulder = [float(getattr(motion, "arm_angle_" + s).Value) for s in ("r", "l")]
    initial_links = {s: matrix(doc, "GArmLink" + s) for s in ("R", "L")}
    initial_fore = {s: matrix(doc, "Compact_fore_" + s) for s in ("R", "L")}
    panel.sliders["elbow"].setValue(250)
    settle()
    assert panel.last_error is None, panel.last_error
    for s in ("R", "L"):
        assert abs(getattr(motion, "elbow_pitch_" + s.lower()).Value - 25) < 1e-8
        assert matrix(doc, "GArmLink" + s) != initial_links[s]
        assert matrix(doc, "Compact_fore_" + s) != initial_fore[s]
    links_after = {s: matrix(doc, "GArmLink" + s) for s in ("R", "L")}
    fore_after = {s: matrix(doc, "Compact_fore_" + s) for s in ("R", "L")}
    panel.sliders["forearm"].setValue(-200)
    settle()
    assert panel.last_error is None, panel.last_error
    for s in ("R", "L"):
        assert abs(getattr(motion, "elbow_fold_" + s.lower()).Value + 20) < 1e-8
        assert matrix(doc, "GArmLink" + s) == links_after[s]
        assert matrix(doc, "Compact_fore_" + s) != fore_after[s]
    start = time.monotonic()
    panel.sliders["elbow"].setValue(100)
    panel.sliders["elbow"].setValue(150)
    panel.sliders["elbow"].setValue(200)
    settle()
    report["coalesced_update_seconds"] = time.monotonic() - start
    assert motion.elbow_pitch_r.Value == 20
    for n, placement in unchanged.items():
        assert matrix(doc, n) == placement, n
    assert [float(getattr(motion, "arm_angle_" + s).Value) for s in ("r", "l")] == shoulder
    # Compare the direct placement preview with the file's saved expressions,
    # evaluated as arithmetic only, without recomputing any features.
    for side in ("R", "L"):
        for stem in namespace["MOVING"]:
            obj = doc.getObject(stem + side)
            expression = next(e for prop, e in obj.ExpressionEngine if prop.lstrip(".") == "Placement")
            expected = list(obj.evalExpression(expression).toMatrix().A)
            assert all(abs(a-b) < 1e-8 for a,b in zip(list(obj.Placement.toMatrix().A), expected)), obj.Name

    calls = []
    def profile(frame, event, arg):
        if event == "c_call" and getattr(arg, "__name__", "") in forbidden:
            calls.append(arg.__name__)
    before_count = panel.update_count
    sys.setprofile(profile)
    try:
        for raw in range(50, 351):
            panel.sliders["elbow"].setValue(raw)
        settle()
        # Directly flush realistic independent poses to time the actual update.
        for raw in range(0, 401, 20):
            panel.sliders["elbow"].setValue(raw)
            panel.sliders["forearm"].setValue(raw - 200)
            panel.apply_pending()
    finally:
        sys.setprofile(None)
    assert calls == [], calls
    assert panel.update_count - before_count <= 22
    assert panel.error_count == 0
    report["forbidden_runtime_calls"] = calls
    report["rapid_input_events"] = 301
    report["pose_update_max_ms_remote"] = max(panel.update_durations_ms)
    report["pose_update_median_ms_remote"] = sorted(panel.update_durations_ms)[len(panel.update_durations_ms)//2]
    for n, placement in unchanged.items():
        assert matrix(doc, n) == placement, n
    view = Gui.activeDocument().activeView()
    view.viewAxonometric()
    view.fitAll()
    import re
    camera = view.getCamera()
    camera = re.sub(r"(?m)^(\s*nearDistance)\s+[^\n]+", r"\g<1> 0.1", camera)
    camera = re.sub(r"(?m)^(\s*farDistance)\s+[^\n]+", r"\g<1> 5000", camera)
    view.setCamera(camera)
    Gui.getMainWindow().resize(1400, 950)
    settle()
    Gui.getMainWindow().grab().save(str(out / "elbow_sliders.png"))
    # A second invocation replaces its own panel rather than adding sliders.
    replacement = namespace["show_panel"](doc)
    settle()
    assert sum(w.isVisible() for w in Gui.getMainWindow().findChildren(QtWidgets.QDockWidget)
               if w.objectName() == "BallCompactElbowSliders") == 1
    for key in ("elbow", "forearm"):
        replacement.sliders[key].setValue(0)
    settle()
    assert replacement.last_error is None, replacement.last_error
    for s in ("R", "L"):
        assert all(abs(a-b) < 1e-8 for a,b in zip(matrix(doc, "GArmLink" + s), initial_links[s]))
        assert all(abs(a-b) < 1e-8 for a,b in zip(matrix(doc, "Compact_fore_" + s), initial_fore[s]))
    # Reproduce a queued drag followed by closing the file. No stale wrapper
    # access, repeated notification, timer loop or unexpected document opening.
    replacement.sliders["elbow"].setValue(170)
    doc_name = str(doc.Name)
    App.closeDocument(doc_name)
    settle()
    assert not replacement.pending and not replacement.timer.isActive()
    assert all(not s.isEnabled() for s in replacement.sliders.values())
    assert replacement.error_count == 0
    doc = App.openDocument(str(model))
    settle()
    assert replacement.doc is doc
    assert all(s.isEnabled() for s in replacement.sliders.values())
    before = matrix(doc, "Compact_fore_R")
    replacement.sliders["forearm"].setValue(-150)
    settle()
    assert replacement.error_count == 0 and replacement.last_error is None
    assert matrix(doc, "Compact_fore_R") != before
    replacement.sliders["forearm"].setValue(0)
    settle()

    # Replace Motion within a live document: caching only the document is not
    # sufficient. Use simple placement-only objects, no geometry generation.
    scratch = App.newDocument("SliderMotionReplacement")
    def new_motion():
        m = scratch.addObject("App::FeaturePython", "Motion")
        for side in ("r", "l"):
            for stem in ("arm_angle", "elbow_pitch", "elbow_fold"):
                m.addProperty("App::PropertyAngle", stem + "_" + side)
        return m
    new_motion()
    for side in ("R", "L"):
        for stem in namespace["MOVING"]:
            scratch.addObject("Part::Feature", stem + side)
    live = namespace["show_panel"](scratch)
    settle()
    scratch.removeObject("Motion")
    settle()
    assert all(not s.isEnabled() for s in live.sliders.values())
    new_motion()
    settle()
    live.sliders["elbow"].setValue(230)
    settle()
    assert live.error_count == 0 and live.last_error is None
    assert live.motion.elbow_pitch_r.Value == 23
    live.close()
    App.closeDocument(str(scratch.Name))
    settle()
    assert hashlib.sha256(model.read_bytes()).hexdigest() == original_hash
    report.update(passed=True, sliders=2, elbow_degrees=[0, 40], forearm_degrees=[-35, 35],
                  both_sides_move=True, forearm_does_not_move_elbow=True,
                  shoulder_and_arm_gears_unchanged=True, neutral_restored=True,
                  duplicate_panel_replaced=True, model_not_saved=True,
                  model_3d_view_visible=True, saved_expressions_match_preview=True,
                  closed_document_safe=True, reopened_document_rebound=True,
                  replaced_motion_object_rebound=True,
                  no_collision_or_geometry_work=True, no_recompute=True)


try:
    main()
except Exception:
    report["error"] = traceback.format_exc()
(out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report), flush=True)
os._exit(0 if report["passed"] else 1)
