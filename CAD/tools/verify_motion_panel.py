"""Exercise the shipped motion macro on the saved V7–V8 files under cad-gui.

Uses real widget values, Apply, and Cancel. Never saves or replaces a model.
"""
import json
import hashlib
import ast
import re
import os
import time
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ["REMOTE_OUTPUT_DIR"])
source = (ROOT / "macros/v7_v8_motion.FCMacro").read_text()
declarations = source.split("if App.ActiveDocument is None:")[0]
namespace = {}
exec(compile(declarations, "v7_v8_motion.FCMacro", "exec"), namespace)
reports = []
versions = tuple(int(value) for value in os.environ.get("CAD_VERIFY_VERSIONS", "7,8").split(","))
if not versions or not set(versions).issubset({7, 8}):
    raise RuntimeError("CAD_VERIFY_VERSIONS must select V7 or V8")

PRINTED = (
    "PendulumFrame", "BatteryCase", "WSGearPrint", "MainGear", "ShellRightJ", "ShellLeftJ",
    "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL", "GSideExtR", "GSideExtL",
    "GArmR", "GArmL", "CapR", "CapL", "GArmLidR", "GArmLidL", "GPoleAdapterR", "GPoleAdapterL",
)
HARDWARE = (
    "MainMotor", "WSMotor", "SideMotorR", "SideMotorL", "Battery", "PoleBearingR", "PoleBearingL",
    "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GXT60", "GCoins",
)


def part_contract(doc, version):
    # Read only literal declarations; never import/execute a migration builder.
    module = type(doc.getObject("GArmR").Proxy).__module__
    revisions = {f"ballgen{version}_functional": "functional", f"ballgen{version}_screwfree": "screwfree",
                 f"ballgen{version}_simple": "simple", f"ballgen{version}_layout": "layout",
                 f"ballgen{version}_stable": "stable", f"ballgen{version}_integral": "integral",
                 f"ballgen{version}_practical": "practical"}
    expected = os.environ.get("CAD_EXPECT_GENERATOR_MODULE")
    if expected and module != expected:
        raise RuntimeError("Unexpected generator module: " + module)
    if module not in revisions:
        raise RuntimeError("Unsupported generator module: " + module)
    revision = revisions[module]
    declarations = {}
    tree = ast.parse((ROOT / f"_v{version}_{revision}.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id in {"PRINTED", "HARDWARE", "PHYSICAL"}
                for target in node.targets):
            try:
                values = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue  # PHYSICAL may be derived from the two literal typed lists.
            if not isinstance(values, (list, tuple, set)) or not all(isinstance(x, str) for x in values):
                raise RuntimeError("Physical-parts declarations must contain object names")
            for target in node.targets:
                if isinstance(target, ast.Name):
                    declarations[target.id] = set(values)
    if revision in {"screwfree", "screwfree_r2", "simple", "layout", "stable", "integral", "practical"}:
        if not declarations.get("PRINTED") or not declarations.get("HARDWARE"):
            raise RuntimeError("Screw-free revisions require literal PRINTED and HARDWARE lists")
        printed, hardware = declarations["PRINTED"], declarations["HARDWARE"]
        required_printed = set(PRINTED) - ({"WSGearPrint"} if version == 8 else set())
        if not required_printed.issubset(printed) or not set(HARDWARE).issubset(hardware):
            raise RuntimeError("Missing core physical parts in screw-free declarations")
        stock_hardware = set(HARDWARE) | {"GSwitchA", "GSwitchB", "GBallast", "GTrimCoins"}
        if hardware - stock_hardware:
            raise RuntimeError("Added non-stock hardware in screw-free revision: " + str(sorted(hardware - stock_hardware)))
        if printed & hardware:
            raise RuntimeError("A part cannot be both printed and stock hardware")
        declared = printed | hardware
        if "PHYSICAL" in declarations and declarations["PHYSICAL"] != declared:
            raise RuntimeError("PHYSICAL differs from typed part declarations")
        return {"physical": declared, "printed": printed, "hardware": hardware, "module": module}
    if os.environ.get("CAD_REQUIRE_SCREWFREE_PROXY") == "1":
        raise RuntimeError("Expected the screw-free revision")
    declared = set().union(*declarations.values())
    if version == 7:
        declared.update("GCoinRetainer" + str(index) for index in range(6))
    if not set(PRINTED + HARDWARE).issubset(declared):
        raise RuntimeError("Incomplete physical-parts declaration for V" + str(version))
    return {"physical": declared, "printed": set(PRINTED), "hardware": set(HARDWARE), "module": module}


def check_physical_parts(doc, version):
    failed = {obj.Name: list(obj.State) for obj in doc.Objects
              if any(state in obj.State for state in ("Invalid", "Error"))}
    if failed:
        raise RuntimeError("Document contains failed recomputes: " + str(failed))
    contract = part_contract(doc, version)
    declared = contract["physical"]
    unexpected = [obj.Name for obj in doc.Objects if obj.TypeId != "App::Part" and hasattr(obj, "Shape")
                  and obj.ViewObject.Visibility and obj.Name not in declared]
    if unexpected:
        raise RuntimeError("Visible construction objects: " + ", ".join(unexpected))
    records = {}
    for name in sorted(contract["printed"] | contract["hardware"]):
        obj = doc.getObject(name)
        if obj is None:
            raise RuntimeError("Missing required physical part: " + name)
        shape = obj.Shape
        if shape.isNull() or not shape.isValid() or shape.Volume <= 0:
            raise RuntimeError("Invalid required physical part: " + name)
        if name in contract["printed"] and len(shape.Solids) != 1:
            raise RuntimeError("Disconnected printed part: " + name)
        if not obj.ViewObject.Visibility:
            raise RuntimeError("Required physical part is hidden: " + name)
        records[name] = {"solids": len(shape.Solids), "volume_mm3": shape.Volume}
    return records


def check_saved_camera(doc, version):
    view = Gui.activeDocument().activeView()
    camera = view.getCamera()
    def field(name, count):
        found = re.search(r"(?m)^\s*" + name + r"\s+([^\n]+)", camera)
        if found is None:
            raise RuntimeError("Saved camera is missing " + name)
        values = [float(value) for value in found.group(1).split()]
        if len(values) != count:
            raise RuntimeError("Invalid saved camera field: " + name)
        return values
    position = App.Vector(*field("position", 3))
    focal = field("focalDistance", 1)[0]
    near = field("nearDistance", 1)[0]
    far = field("farDistance", 1)[0]
    bounds = App.BoundBox()
    for name in part_contract(doc, version)["physical"]:
        obj = doc.getObject(name)
        if obj and obj.ViewObject.Visibility:
            shape = obj.Shape.copy()
            shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
            bounds.add(shape.BoundBox)
    outward = view.getCameraOrientation().multVec(App.Vector(0, 0, 1))
    distance = (position - bounds.Center).Length
    if distance < 2 * bounds.DiagonalLength or (position - outward * focal - bounds.Center).Length > 0.5:
        raise RuntimeError("Saved camera lies inside the assembly or has the wrong orbit center")
    if not 0 < near < far:
        raise RuntimeError("Saved camera has invalid clipping distances")
    for x in (bounds.XMin, bounds.XMax):
        for y in (bounds.YMin, bounds.YMax):
            for z in (bounds.ZMin, bounds.ZMax):
                depth = (position - App.Vector(x, y, z)).dot(outward)
                if not near < depth < far:
                    raise RuntimeError("Saved camera clips part of the assembly")
    return {"position": list(position), "focal_distance": focal, "near": near, "far": far,
            "distance_from_assembly_center": distance, "assembly_diagonal": bounds.DiagonalLength}


def appearance(obj):
    # A topology update can expand one uniform material into a per-face array.
    # Compare the actual displayed 8-bit palette, not its storage multiplicity.
    return tuple(sorted({tuple(round(255 * float(c)) for c in material.DiffuseColor[:3])
                         for material in obj.ViewObject.ShapeAppearance}))


def world_center(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    volume = sum(solid.Volume for solid in shape.Solids)
    if volume <= 0:
        raise RuntimeError("Cannot measure physical center: " + obj.Name)
    center = App.Vector()
    for solid in shape.Solids:
        center += solid.CenterOfMass * solid.Volume
    return center / volume


def placement_error(actual, expected):
    axes = (App.Vector(1, 0, 0), App.Vector(0, 1, 0), App.Vector(0, 0, 1))
    return max((actual.Base - expected.Base).Length,
               *((actual.Rotation.multVec(axis) - expected.Rotation.multVec(axis)).Length for axis in axes))


def select_document_view(doc):
    # A fresh private profile opens the Start page after restoring the model.
    # Select only the model's internal MDI tab, on the runner's isolated display.
    # Do not activate or raise a desktop window.
    widgets = namespace["QtWidgets"]
    matches = [(mdi, window) for mdi in Gui.getMainWindow().findChildren(widgets.QMdiArea)
               for window in mdi.subWindowList()
               if window.widget().metaObject().className() == "Gui::View3DInventor"
               and window.windowTitle().startswith(doc.Label + " : ")]
    if len(matches) != 1:
        raise RuntimeError("Cannot identify the reopened model's internal view")
    mdi, window = matches[0]
    mdi.setActiveSubWindow(window)
    Gui.updateGui()
    if mdi.activeSubWindow() != window:
        raise RuntimeError("The model view is obscured by another internal tab")


def settle_gui(seconds=.3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        Gui.updateGui()
        time.sleep(.05)


def check_panel_visible(panel):
    if not panel.form.isVisible():
        parents = []
        widget = panel.form
        while widget is not None:
            parents.append({"class": widget.metaObject().className(),
                            "name": widget.objectName(), "visible": widget.isVisible()})
            widget = widget.parentWidget()
        raise RuntimeError("The motion panel is not visible: " + str(parents))


for version in versions:
    model = ROOT / f"Ball_v{version}.FCStd"
    doc = App.openDocument(str(model))
    if getattr(doc, "RecomputesFrozen", False):
        raise RuntimeError("The delivered document freezes recomputes")
    physical_parts = check_physical_parts(doc, version)
    select_document_view(doc)
    settle_gui()
    saved_camera = check_saved_camera(doc, version)
    Gui.activeDocument().activeView().saveImage(str(OUT / f"v{version}_initial_reopened.png"), 1600, 1200, "White")
    panel = namespace["MotionPanel"](doc)
    params = panel.params
    original = dict(panel.original)
    coupled_names = [stem + side for side in ("R", "L") for stem in
                     ("GArmGear", "GSideExt", "GArm", "GArmRetainer", "GArmKeeper", "GArmSpacer", "GBearingSpacer", "GOutputSpacer")
                     if stem + side in part_contract(doc, version)["physical"]]
    original_placements = {name: doc.getObject(name).getGlobalPlacement() for name in coupled_names}
    original_coin_center = world_center(doc.getObject("GCoins"))
    is_layout = part_contract(doc, version)["module"].endswith(("_layout", "_integral", "_practical"))
    fixed_layout_names = ["MainMotor", "Battery", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown"]
    if version == 7:
        fixed_layout_names += ["GArmPlateR", "GWSRetainerClip", "GMainFork"]
    fixed_layout_centers = {name: world_center(doc.getObject(name))
                            for name in fixed_layout_names
                            if is_layout and doc.getObject(name) is not None}
    fixed_trim_centers = {name: world_center(doc.getObject(name))
                          for name in ("GTrimCoins", "GBallast", "GBalancePod", "GBalanceCover",
                                       "GBalanceCassette", "GTrimCassette", "GTrimCover")
                          if name in part_contract(doc, version)["physical"]}
    colors = {obj.Name: appearance(obj)
              for obj in doc.Objects if obj.ViewObject and obj.ViewObject.Visibility
              and hasattr(obj.ViewObject, "ShapeAppearance")}
    overrides = [obj.Name for obj in doc.Objects if obj.ViewObject
                 and getattr(obj.ViewObject, "OverrideMaterial", False)]
    if overrides:
        raise RuntimeError("Part colors overridden by a parent material: " + ", ".join(overrides))
    if len({color for palette in colors.values() for color in palette}) < 6:
        raise RuntimeError(f"V{version} lost its distinct part colors")
    Gui.Control.showDialog(panel)
    settle_gui()
    check_panel_visible(panel)
    for name, widget in panel.inputs.items():
        widget.setValue(original[name] + 1.0)
    started = time.monotonic()
    panel.apply()
    apply_seconds = time.monotonic() - started
    applied = {name: namespace["degrees"](getattr(params, name)) for name in original}
    if any(abs(applied[name] - original[name] - 1.0) > 1e-7 for name in original):
        raise RuntimeError(f"V{version} Apply did not set all three angles")
    delta_arm = App.Placement(App.Vector(), App.Rotation(App.Vector(1, 0, 0), 1))
    coupled_errors = {name: placement_error(doc.getObject(name).getGlobalPlacement(), delta_arm * before)
                      for name, before in original_placements.items()}
    if any(error > 1e-5 for error in coupled_errors.values()):
        raise RuntimeError("Output parts did not follow actual arm motion: " + str(coupled_errors))
    expected_coin_center = App.Rotation(App.Vector(0, 1, 0), -1).multVec(original_coin_center)
    coin_motion_error = (world_center(doc.getObject("GCoins")) - expected_coin_center).Length
    if coin_motion_error > 1e-5:
        raise RuntimeError("The coin mass did not follow actual weight-shift motion")
    fixed_trim_errors = {name: (world_center(doc.getObject(name)) - value).Length
                         for name, value in fixed_trim_centers.items()}
    if any(error > 1e-5 for error in fixed_trim_errors.values()):
        raise RuntimeError("Fixed balance weights moved with the swing cradle: " + str(fixed_trim_errors))
    fixed_layout_errors = {name: (world_center(doc.getObject(name)) - value).Length
                           for name, value in fixed_layout_centers.items()}
    if any(error > 1e-5 for error in fixed_layout_errors.values()):
        raise RuntimeError("Relocated fixed hardware moved with the cradle: " + str(fixed_layout_errors))
    settle_gui()
    check_panel_visible(panel)
    Gui.getMainWindow().grab().save(str(OUT / f"v{version}_motion_panel.png"))
    started = time.monotonic()
    panel.reject()
    cancel_seconds = time.monotonic() - started
    restored = {name: namespace["degrees"](getattr(params, name)) for name in original}
    if restored != original:
        raise RuntimeError(f"V{version} Cancel did not restore original angles")
    if any(placement_error(doc.getObject(name).getGlobalPlacement(), before) > 1e-5
           for name, before in original_placements.items()) or (world_center(doc.getObject("GCoins")) - original_coin_center).Length > 1e-5:
        raise RuntimeError("Cancel restored control values but not the physical assembly")
    if any(appearance(doc.getObject(name)) != value for name, value in colors.items()):
        raise RuntimeError(f"V{version} macro changed part colors")
    check_physical_parts(doc, version)
    check_saved_camera(doc, version)
    reports.append({"version": version, "controls": params.Name, "applied": applied, "restored": restored,
                    "colors_preserved": True, "motion_panel_visible": True,
                    "apply_seconds": apply_seconds, "cancel_seconds": cancel_seconds,
                    "coupled_placement_errors": coupled_errors, "coin_motion_error_mm": coin_motion_error,
                    "fixed_trim_motion_errors_mm": fixed_trim_errors,
                    "fixed_layout_motion_errors_mm": fixed_layout_errors,
                    "saved_camera": saved_camera,
                    "physical_parts": physical_parts, "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
                    "generator_module": part_contract(doc, version)["module"],
                    "generator_sha256": hashlib.sha256((ROOT / "generator" / (part_contract(doc, version)["module"] + ".py")).read_bytes()).hexdigest()})
    App.closeDocument(doc.Name)
    settle_gui()

(OUT / "motion_panel_report.json").write_text(json.dumps(reports, indent=2))
print("Motion panel Apply, Cancel, and color preservation passed for V" + ", V".join(map(str, versions)) + ".")
