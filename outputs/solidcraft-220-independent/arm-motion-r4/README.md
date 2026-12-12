# Ø220 R4 arm motion test

**Result: the CAD drives move correctly, but the assembly fails clearance.** The right arm interferes with the right shell in the documented pitch range. This test ran headlessly on the `cybersaemi` workstation using SolidCraft 0.51.2 and FreeCAD 1.1.3.

## Confirmed interference

- **Right forearm against the right shell.** With the shoulder, fold and shell roll at 0°, the forearm clears the shell at 45° pitch and shares **61.724 mm³** at 50°. Direct Booleans on the original shell cap and the native-export cap agree. On this path, the 0.01 mm³ threshold is bracketed between **48.594° and 48.672°**. The forearm and shell are the same bodies in the earlier full candidate and in the R4 overlay. [Exact shell witnesses](shell-witness.json)
- **Right housing against the right shell.** With elbow pitch and fold compensated to zero, ±10° of shoulder rotation produces approximately **287.113 mm³** of interference at each sample. Both shell caps reproduce the results. The R2 case produces the same interference. The exact neutral housing-shell calculation remains open because the two cap representations disagree at that pose. [Exact shell witnesses](shell-witness.json)
- **Both links against their arm housings in negative pitch.** In the isolated pitch-motor tests, +30° motor input gives −24.452° physical elbow pitch and overlaps of **13.831 mm³ on the left** and **1.377 mm³ on the right**. With shoulder and fold held at zero, the 0.01 mm³ thresholds occur near **−4.6°** and **−14.1°** of physical pitch. Both are outside the documented 0–50° design pitch range. The left shoulder motor alone can also enter negative elbow pitch through the linkage law. The same three endpoint contacts reproduce with the R2 cases. [Signed interference witnesses](witness-edges.json)

## What passed

- All six Side, Pitch and Hand input parameters moved their geometry in both directions. All **12 signed tests** and all **four coupled tests** matched the saved rigid-body laws and returned to the exact starting metrics. The largest measured centroid residual against the expected coupled pose was about 0.000000000025 mm. This checks CAD transformations. [Native kinematic results](native.json)
- The Operating projection loaded **70 bodies with zero timeline errors**. Six Service configurations opened without timeline errors. A left Pitch cartridge trial measured 60 mm of withdrawal and 2.30 mm of lift. Both the Service and Operating returns matched. The complete physical service path was outside this check. [Native service results](native.json)
- The collision sweep includes **126 sampled pose records**, covering 0–50° pitch, −35° to +35° fold, shoulder diagnostics through ±30°, combined arm positions and shell roll at 45° increments with four weight-shift settings. The 232 tested arm-to-main-chassis pairs excluded interference with the uncut frame, which bounds the current cut-only frame. The right-side bay frame was also present as a native operand. [Collision sweep](clearance.json) · [Chassis proof](frame-superset-clearance.json)

## Model and limits

The local input was the `Ø220-Ball.x13-repacked-sculpted-r5.sc` checkpoint, SHA-256 `007b2cc4285d3c40ad3285cc1f8765b468482d9c884ff3dc4610a00e063170e4`. The verification copy replaces only the two arm case STEP payloads. The stored motion equations, configurations, occurrences and other archive members match the checkpoint. The archive guard also verifies the replacement geometry against the published R4 preview. [Input and overlay checks](archive.json)

The collision checks use source-derived native STEP exports with the motion transforms checked against SolidCraft. The right-shell export did not match the native whole-shell mass properties. Both source and native-export caps cropped at world X = 13.5 mm reopened as valid solids with 516 faces and agreed in volume to 0.000281 mm³. The retained cap covers the paired bodies in all credited right-arm samples. Candidate shell intersections were rechecked directly using both caps. [Right-shell screening](shell-source-clearance.json) · [Direct rechecks](shell-witness.json)

The test samples poses and checks selected pairs. Continuous clearance, some historical or non-arm drive pairs, loaded operation, firmware travel limits, strength, print fit and physical hardware motion remain open. The local firmware has a two-axis direct-drive arm limit, which does not establish safe limits for this six-input CAD mechanism. [Verification summary](verification.json)

## Reproduce on the workstation

Set `RCBALL_MOTION_BASE` to a local copy of the pinned R5 archive. `stage.py` verifies the archive and builds a temporary full-assembly R4 input. `native_run.py` runs the 70-body native projection and exports the required neutral STEP bodies. `collisions.py` checks the main pose grid. Its `--archived-frame` and `--right-shell-cap` modes cover the chassis and right-shell queries. `witness_edges.py` refines the signed-command overlap thresholds, and `shell_witness.py` independently repeats the shell contacts and checks the preceding R2 case. Use SolidCraft headlessly and FreeCAD’s Python runtime for the collision scripts.
