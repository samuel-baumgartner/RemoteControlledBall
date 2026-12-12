# MOTOR IMPLEMENTATION HANDOFF: BLOCKED — NOT ACCEPTED / DO NOT INSTALL

No accepted motor result is available. This directory contains a reproducible partial implementation and measured failure evidence, in the requested canonical-named model. The laptop canonical and shared input have not been written. No compact delta has been applied here. Parent owns combined acceptance, guarded installation and GUI refresh.

## Blocking contradiction in preserved hardware

There are EIGHT physical motors, including two inside EACH GElbow compound:

| Physical motor | Saved shape identity | Mount/service status |
|---|---|---|
| Main | MainMotor | New connected locating cradle and two release tongues; seated clear; finite signed translation/rotation probes blocked; continuous released envelope FAILS |
| Weight shift | WSMotor | Existing connected BatteryCase cradle/roof tongues preserved; finite probes blocked; reconstructed released cradle FAILS connected topology; off-frame subassembly service unqualified |
| Side right | SideMotorR | New bottom-loading frame mouth and connected deep snap tongues; seated clear; finite probes blocked; released envelope FAILS at front/boss region |
| Side left | SideMotorL | Same bottom-loading treatment and failures as right |
| Pitch right | GElbowR.Solids[0] (zero-based) | 35.2 x42 x42mm, 60057.580878mm3; intersects BatteryCase 294.384mm3 and GSwitchA 3.763314mm3; no qualified positive mount/service path |
| Hand right | GElbowR.Solids[5] | 39.86795 x46.69436 x42mm saved envelope, 59608.283403mm3; intersects MainGear 6576.599207mm3 and right motor lid 4131.867847mm3; physically incompatible seated geometry |
| Pitch left | GElbowL.Solids[0] | 35.2 x42 x42mm, 60057.580878mm3; intersects BatteryCase 355.342055mm3 and GSwitchB 3.763314mm3; no qualified positive mount/service path |
| Hand left | GElbowL.Solids[5] | 37.8 x42.000076 x42.000086mm saved envelope, 59808.953480mm3; intersects left motor lid 4089.387823mm3; no qualified positive mount/service path |

`compound-motor-inventory.json` enumerates EVERY constituent solid in GElbowR/L. Remaining seven members per compound are much smaller pulleys/belt spans; the motor bodies are members 0 and 5. Body/boss/shaft/connector construction features of Main/WS/Side motors are not additional installed motors. Cord objects containing `motor` in their names are transmission contacts/fasteners.

The right hand motor/MainGear overlap is present directly in the attested shield input, independently reproduced in `attested-input-blockers.json`, NOT introduced by the motor delta. Both shapes/poses/interfaces are frozen by the task. Cutting mount material cannot resolve an overlap between those two physical hardware solids. No motor was moved, shrunk, shaved or discarded. GElbowR/L remain EXACTLY unchanged, despite the later authorization for motor-local additions. Their permanent hardware conflict needs a baseline scope decision before a physical insertion/retention acceptance is possible. `compact-input-blockers.json` repeats the diagnostic on the coordinator's exact accepted compact target when available.

## Input, partial output and merge contract

Attested input SHA256: `54c6eec01c210cba824bfaed16b64d21c25bb55a2c025c98b276513f9278cdb7`.

Final compact target: `../spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd` (old alias removed). Compact target SHA256 verified: `2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b`. It was read only for blocking diagnostics, never merged or written. Combined validation is still required AFTER motor acceptance; there is no combined accepted result here.

Partial output: `Ball_v8_spatial_elbows_connected.FCStd`. See `manifest.json` for its exact hash and artifact hashes. The canonical name is NOT readiness approval. `apply_motors.apply(document)` is the idempotent motor-only integration entry point. It snapshots every existing property and shape, checks preservation, and checks that all changed frame material lies in explicit motor edit domains. It preserves shield placements, sizes and mount material, all motor poses/shapes, all drive/gear/bearing interfaces, all GElbow/GArm/GArmLink/Cord geometry and source features. BatteryCase is reassigned identically; no actual BatteryCase delta is implemented. A versioned marker prevents duplicate application. Parent must not apply this partial delta for installation while HOLD remains.

## Implemented geometry / precise domains

Main motor: rigid locating walls with nominal 0.25mm per-side clearance (0.5mm total axial/lateral play); two 1.2mm x8mm spring tongues, ~33mm active span, nominal 0.95mm body overlap and 0.25mm extraction gap, 1.5mm release displacement. Estimated small-deflection strain ~0.25%, not physical force/fatigue evidence. The rigid walls are intended to react torque without permanently stressed springs. Actual saved main motor +0.3/+1/+3mm along extraction intersects the retained frame by 0.7600/16.1367/161.9830mm3 (`main-capture.json`), demonstrating positive capture in that direction only.

Main frame edit domain: local U [-21.7,21.7], V [-26,26], W [-23.1,25.1] mm, transformed by `systems(document)['MainMotor']`, excluding all existing shield mount-domain BREPs. U is shaft +X; V/W are saved motor local +Y/+Z; W points upward/rearward. `MainMotor-edit-domain.brep` is the exact domain.

Side motors: downward body/connector and shaft clearance mouths, with two deep spring tongues per motor catching beyond the 4.5mm body chamfer onto the flat bottom. Tongue nominal active span 38.4mm, thickness 1.2mm, width 8mm, release displacement 5.7mm, flat-face overlap 0.65mm; approximate small-deflection strain 0.70%. Local axes are outboard shaft U, lateral V, global downward W. Body cut U±20.05,V±21.45,W[-21.45,100]; shaft cut U[19.45,43.55],V±2.8,W[-2.8,100]; spring slots U[1,11],abs(V)[21.35,30],W[-17,25], plus exact tongue solids. Root lands remain connected to frame walls. Exact transformed union domains: `SideMotorR/L-edit-domain.brep`. The front boss path is NOT yet adequately relieved and service is unaccepted. Shaft channels stay in outboard X45.2..69.3 (mirrored left), away from pole bearing seats; no shaft, gear or bearing geometry is altered.

Side lids are locally trimmed against the expanded main body and actual added frame material, removing the baseline main/lid intersections (412.8686/391.5338mm3). Exact permitted lid cutters: `GArmLidR/L-edit-domain.brep`. These lids still intersect the preexisting compound hand motors, as recorded above; full eight-motor seated acceptance FAILS.

## Verification, including failed items

`validation.json`: save/reopen preservation of every preexisting object/property/BREP PASS; idempotence PASS; changed frame/lids and unchanged BatteryCase each one valid solid; four named motors and added mount material have no seated intersections. This report deliberately does NOT imply the compound motors pass. `all-motor-seated.json` records their failures.

`final-dof.json`: all 12 signed probes (±0.8mm along three axes, ±2deg around three axes) blocked for each of the four named motors. This is a finite diagnostic, NOT a complete six-dimensional contact-Jacobian, coupled escape or measured backlash proof. Compound motor finite probes in `compound-motor-retention.json` are invalid as retention evidence because those motors already intersect other parts while seated.

`sweeps.py` constructs conservative analytic swept unions of body/boss/full-shaft/connector bounding prisms, verifies containment of the actual SAVED motor at the seat and independent interior path positions, and requires one valid solid. These guarantee complete linear-path coverage; overlap is a failed conservative clearance proof, not necessarily the exact physical interference volume of the motor. `service.json` records main released-frame envelope overlap 1137.2814mm3 plus a small lid overlap, and side released-frame overlap 149.2480mm3 each. These failures MUST NOT be called insertion passes.

Release geometry uses actual saved tongue material, root-fixed continuous piecewise-affine bending with conserved volume, retaining a rigid root band. Main and side released mounts stay connected. WS release reconstruction still returns three solids, so it fails closed. No proof is obtained by deleting clips or moving disconnected tips. Finger access, simultaneous release reach, complete assembly order and reverse removal remain unqualified.

`paths.py` records conservative complete motor path obstacles, including installed shields, other motors and electronics. The old face-extrusion compound sweep implementation is NOT accepted as a continuous proof; `subassembly-paths.json` is exploratory only and its apparent pass is superseded by the conservative swept-envelope failures. No complete noncircular pre-removal sequence is approved. Shell-open assembly is necessary, not sufficient.

`sampled-motion.json`: case/frame overlap 29.450234mm3 at neutral; `motion-baseline-comparison.json` proves the exact SAME overlap existed in the attested input, with no added overlap at swing -60/0/+60 degrees. Continuous operating-motion proof remains unqualified. `recompute-guard.json` proves normal recompute does not replace the saved motor frame geometry (zero symmetric volume change).

## Leads, manufacture and physical limits

Named motor models include molded 9.4 x16.2 x8mm connectors and 23.5mm shafts; compound stator models have their saved shaft/boss bodies but no measured wire harness. Conductors, lead exit direction/length, plug tails, bend radii and strain relief are unmodeled/unknown. No invented lead envelope is claimed as measured hardware. Real prewired motor insertion is not certified.

The changed frame/lids are connected printable solids, but no sliced print/support-access qualification has been performed. Whole-frame orientations need removable supports under some cradle/hook regions, removed through the open motor mouths before assembly. No floating wedge is called self-supporting. Proposed accessible support removal is not a validated slicer plan. Print orientation, actual print fit, insertion/release force, torque loads and fatigue remain unqualified. No physical testing is claimed.

All exact commands/runtime dependencies are in `COMMANDS.txt`. Run with provided `reports/v9-resume/deps` runtime and offscreen launcher. Collision batches use `CAD/tools/parallel_collision.py:check_pairs`, fresh BREP snapshots and worker processes; worker errors/timeouts fail closed. Execution stayed on pop-os, no laptop/AWS work, no subagents/worktrees/desktop windows or external messages. The delivery ZIP is engineering handoff evidence ONLY.
