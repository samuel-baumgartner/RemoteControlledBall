# V7–V8 assembly and validation

V7 and V8 now use the user's physically tested main-pinion press fit, with no
separate main-pinion thrust key. Their XT60 connector retention is integral
with the larger holder instead of a separate lower gate. V8's WS motor is
retained by exposed latches on the cradle, replacing its separate motor keeper.

Use the matching full kit and numbered assembly/service guide:

- [V7 guide](revision_integral_v7/ASSEMBLY.md): 26 supplied STLs.
- [V8 guide](revision_integral_v8/ASSEMBLY.md): 26 supplied STLs.

The canonical files are `Ball_v7.FCStd` and `Ball_v8.FCStd`;
matching complete kits are `print_screwfree_vN/` and `print_screwfree_vN.zip`.
Reuse the two existing V2 shell halves and selected 8 × 22 × 7.5 mm bearings.
All motor shafts remain 23.5 mm. The tested main pinion and stock shaft geometry
are preserved. No screws, nuts, grub screws, adhesive or machined shafts are
required. Follow the version guide before closing the shell; supports must be
cleared while the motor bays, board faces and connector holders are accessible.

V7/V8 balance uses the existing motor, battery and electronics mass. No fixed
balance coins or cassette are added. Their 32 moving 10 Rp coins and full
−90°…+90° weight-shift range remain. Updated independent whole-ball estimates
include the removed/combined part masses and both saved V2 shell centers. Each
model's nominal left/right maximum lean differs by no more than 0.25°; real
printed masses and wiring require physical calibration. Actual battery lead
length remains unmeasured: use the explicit route and length assumptions in
the matching guide before printing. CAD geometry checks do not measure snap
force, fatigue, strength, motor torque or powered operation.

Restart FreeCAD once for the updated installed BallGen modules, then reopen
the matching native file. The local `Mod/BallGen` links to `CAD/generator`.
Other profiles can run `python3 CAD/tools/install_generators.py`. The macro
`CAD/macros/v7_v8_motion.FCMacro` provides actual coupled Apply/Neutral/Cancel
motion and preserves saved part colors. No import-security setting needs to
be disabled.

Exact native/source/kit/evidence hashes and backups are recorded in
`functional_release.json`. Independent GUI and nominal balance proof:
`validation_common/integral_release_verification_20261103T162858`. Verify the installed kits with
`python3 CAD/tools/verify_release_package.py`. Rebuild only in an isolated
shared runner job, using `cad-gui CAD/_v7_integral_rebuild.py` or
`cad-gui CAD/_v8_integral_rebuild.py`; fetch that exact printed job ID.
