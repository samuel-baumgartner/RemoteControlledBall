Confirmed: **real physical-body interference**, inherited unchanged in the connected, accepted compact, and older powered inputs. No CAD fix or source save was performed.

Exact OCC common volumes, identical across all three inputs:

- Whole identified hand motor solid ∩ MainGear: **6576.5992067669 mm³**.
- Actual existing motor material ∩ source body box ∩ MainGear: **6417.4838216775 mm³**. This is the strongest body-core proof, excluding boss, shaft, connector and material removed by historic shaving.
- Plain analytic 34 × 42 × 42 mm source body box ∩ MainGear: **6440.9497056336 mm³**. This is an ideal box test, not the actual-material result above.

The body core is x26..60, y−48..−6, z0..42 in Pendulum coordinates. It has 59449.1680 mm³ of actual remaining motor material. Identity was selected by dimensions, bounds and volume, independently of subshape ordinal; it resolves to GElbowR.Solids[5] in each input. The whole motor is one valid solid, 59608.2834 mm³, 15 faces with plane/cylinder/sphere surfaces. It is separate from MainMotor, with zero mutual common volume in the neutral pose.

Placement proof: `s=o.Shape.copy(); s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement`. Both objects have common parent Pendulum. Native Shape.Placement equals object Placement; therefore the existing simpler assignment to global Placement gives the same geometry here (zero symmetric-difference volume; matrix residual at most 1.42e−14). MainGear's own nonidentity placement is already included exactly once. Parent-local, native loaded world, and neutral recomputed whole common volumes agree to numerical precision. All matrices and expression chains are in audit.json.

The true rigid common-ancestor Rx(23°) test left-multiplies BOTH shapes while preserving their relative placement: whole overlap remains 6576.5992067669 mm³, with maximum volume error 1.64e−11 mm³. Actual core overlap remains 6417.4838216776 mm³. In contrast, changing Motion.chassis_angle alone also changes MainGear phase through `(shell_angle-chassis_angle)*ring_teeth/pinion_teeth`; its 10.2405423450 mm³ volume change is labelled `coupled_chassis_only_gear_phase_volume_change_mm3`. It is not a rigid-transform invariance error.

MainGear is the visible final Part::Cut, labelled “Main pinion: unchanged user-tested stock stepper press fit”, based on hidden MainGearBody minus GMainBore. MainGearBody is construction geometry, not the tested final object. Neither tested object is a link or proxy. MainGear is in the inherited physical printed-parts list (CAD/_v9_practical.py), not a mesh or reference-only envelope. Its R2.65 bore and MainMotor's R2.5 shaft share the X-axis through y−30.6417777248, z25.7115043875. The nominal hand shaft is at y−27,z21, a different parallel axis. This is not nominal hand-shaft capture or gear tooth meshing contact.

Source diagnosis: add_hand_dof.py creates the stated box/boss/stub and checks the hand motor only against MainMotor and shell; MainGear is omitted. That source uses the correct general world placement helper. Supplied save_simple_elbow.py was absent at its stated path, so that intermediate history is not independently attested. The three final CAD files directly show the same inherited interference. Compact apply_compact.py preserves out-of-scope bodies, including GElbowR and MainGear.

Audit scope correction: both GElbowR and MainGear are in the compact visible environment and neither is in allnew. environment.py only generates new/changed transmission versus environment pairs (GArm checked as delta), with some old rotor internals clipped at abs(x)<103.1. **This pair was omitted entirely as environment–environment**, not improperly removed by the intentional rotor-contact exclusion. This finding does not invalidate the geometric checks actually performed within that scope. No whole-ball clearance claim is justified.

BRep bounds note: the OCC `BoundBox` values in audit.json are conservative/non-tight for some trimmed curved geometry. In particular, the actual-core common's reported BRep bounds extend beyond the analytic box. The code and exported operand/result correspondence were checked; no field mix was found. Independent output vertex extents are x26..60, y−48..−8.6935447, z3.7632714..42 for the actual-core common. Vertex extents are reported separately, not claimed as a tight curved-surface bound. Positive valid common volume, not loose bounds, establishes the interference.

Evidence: [overview](interference-overview.png) shows orange hand motor, blue MainGear, gray separate MainMotor and red actual intersection. The parent inspected this retrieved PNG and confirmed visible geometry. The attempted cutaway PNG is entirely white and is excluded from visual evidence. Its earlier inspection claim was incorrect; the positive exact common-volume and transform proofs remain the basis of this diagnosis. Rendering used only diagnostic BRep copies on isolated Xvfb / Mesa llvmpipe; no diagnostic master FCStd was saved and no GPU performance claim is made.

Minimum recommended fix scope for coordinator decision: relocate the internal hand motor and reroute its inboard belt to the same coaxial output, preserving the external compact joint and MainMotor/MainGear interfaces. No design search or fix attempted. Required audit expansion: whole-assembly physical pair inventory including all eight motors, main gear, bodies, and complete new mount/service paths. Other known assembly blockers are outside this narrow confirmation.

Input SHA256 values verified before opening, after unsaved closure, and at final report completion:

- Connected: `54c6eec01c210cba824bfaed16b64d21c25bb55a2c025c98b276513f9278cdb7`
- Compact: `2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b`
- Powered: `98461adc73ad4b3c4d96def1e0e856d584cb8aa9faa17cb5aaab95cdc033624f`

See audit.json for complete measurements, sourcehashes.json for read-only evidence hashes, COMMANDS.txt and the scripts/logs for reproduction. Execution occurred directly in this existing pop-os checkout; disk and GPU/display were inspected first. All new files are confined to this directory.
