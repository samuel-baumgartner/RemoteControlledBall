# CNC shield candidate — integration instructions

Work is confined to this directory. Shared source FCStd and elbow outputs were not written.

The input is the attested connected model `outputs/spatial-elbow-cord/Ball_v8_spatial_elbows.FCStd` (19,151,347 bytes), SHA256 `98461adc73ad4b3c4d96def1e0e856d584cb8aa9faa17cb5aaab95cdc033624f`. The requested `outputs/spatial-elbow-cord-review/current` directory is absent on this checkout. The connected input's integration attestation confirms this hash and its laptop verification; an older practical model was not substituted.

## Layout and retention

Both saved real 69 ×54 ×9.8 mm shield solids are retained at their original sizes. Only their placements change. Both remain direct Pendulum children, inheriting chassis motion once.

* Shield 1: horizontal backing Z=58; envelope X±34.5, Y±27, Z58..67.8. Component face points +Z. Minimum normal headroom to the R94.5 inner spherical shell at its extreme corners is approximately 15.93 mm; reserve 12 mm over the central component face.
* Shield 2: vertical rear backing Y=-63; envelope X±27, Y=-72.8..-63, Z±34.5. Component face points -Y. Minimum normal shell headroom at extreme corners is approximately 10.93 mm; reserve 10 mm over the central component face.

Each board has its own backing cradle, four corner stops, and two independent opposing spring tongues. Hooks overlap each envelope by 0.6 mm. The supported 45° hook ramp starts at W10.1; at the board edge the underside is W10.9 (1.1 mm above the modeled component envelope). Springs are 20 mm active length ×1.2 mm bending thickness ×2.2 mm backing thickness. Push BOTH tongues outward 1.6 mm to release that board; the other board stays retained. The hooks are geometric positive stops, not friction-only retention.

Service requires the split shell open. Shield 1 lifts along +Z. Shield 2 first moves 6 mm outward (-Y), then upward (+Z). The reverse paths insert them with tongues held open. Release each tongue after seating. The rear frame tongue is retained by a local U brace below the rear board and behind its reserved component-access space.

Mounts are integral local frame material and connect to the existing frame. No floating support bodies are supplied. `cut-domain-*.brep` and `mount-domain-*.brep` define the precise permitted removal/addition domains. The application checks that removed and added frame volume outside these domains is zero and that the resulting frame remains one valid solid.

## Reproduce / integrate onto the elbow agent's eventual latest model

From project root:

```sh
outputs/cnc-shield-spacing/run.sh apply_shields.py /absolute/path/to/latest-connected.FCStd /home/oliver/.t3/projects/remotecontrolledball-cad-validation/outputs/cnc-shield-spacing/Ball_v8_cnc_shields_candidate.FCStd
outputs/cnc-shield-spacing/run.sh validate.py
```

The wrapper uses `reports/v9-resume/deps/squashfs-root/usr/bin/python`, `PYTHONHOME=reports/v9-resume/deps/squashfs-root/usr`, and `PYTHONPATH=$PYTHONHOME/lib`. Collision workers use `reports/v9-resume/deps/FreeCADCmd`, the checkout's bundled FreeCAD 1.1.4/OCCT runtime. It unsets DISPLAY/WAYLAND_DISPLAY and uses offscreen Qt; no window is opened. Independent collision pairs run through `CAD/tools/parallel_collision.py:check_pairs` with fresh BREP snapshots and independent worker processes. A failed/incomplete batch is a failure.

The apply script requires a separately named output inside this directory, never writes its input, and recognizes its versioned marker on a second application. On a new latest elbow input it snapshots all existing properties and shapes; only the two shield placements and the local PendulumFrame shape may change. Validation must be rerun after integration. Parent should coordinate that input with the elbow agent before applying.

## Manufacturing limits

These are CAD envelopes, not a detailed component/connector map. Check actual PCB edge/component positions before fabrication. Release strains and loads have not been physically qualified. This is not a print/load qualification.

A standalone cradle's natural print orientation is its backing plane down; spring tongues are in that plane with open through-slots and supported 45° hooks. In the integrated frame the cradle planes are orthogonal: whole-frame printing requires accessible removable supports under the cradle/tongue regions appropriate to the chosen frame orientation. It is not claimed to be support-free. Keep the release slots clear, remove support material, and qualify printer tolerances/flexure material on a small coupon first. No render or sliced-print qualification is asserted.

Machine: pop-os, linked environment `5ba7006e-b7f9-4496-aa9e-09376052e9df`; active shared POLICY read before heavy CAD. Root filesystem had 544 GB free before candidate creation. No laptop/AWS heavy execution; no shared model, elbow script or elbow artifact changed.

## Tested results

`validation.json`: passed; 9,584 exact/bounding-box collision pairs across chassis 0°, 23°, ±60°, 120°, 180°, 240°, 300° and shoulder 0°/60°, no intersections. Both access and open-shell removal paths passed, including released-frame geometry. Shield separation is 42.9913 mm.

`reopen-preservation.json`: passed for all 431 pre-existing objects. App::Part aggregate Shape is derived from its children and necessarily follows the authorized frame/placement changes; its Group and other properties remain preserved. 408 unrelated archived BREP payloads have identical structure/geometry within <1e-9 numeric roundoff; OCCT Free/Modified/Checked cache flags are not geometry changes. The two shield envelopes retain exact local vertices and volumes after reopen.

`engagement.json`: each unreleased clip pair blocks a 3 mm outward board lift with 5.28 mm³ exact interference. With ideal tongue-tip retraction, that interference is zero. This verifies geometric capture/release, not elastic or physical qualification.

`continuous-motion.json`: unchanged source elbow evidence bounds all moving transmission material to radius ≥98 mm throughout its audited root/fold ranges. Added mount material has maximum radius 93.9643 mm, giving ≥4.0357 mm continuous separation, invariant under chassis rotation. Shell collar/gear interactions also use the separate sampled exact CAD checks; no claim that a spherical bound alone checks every shell feature.

Additional exact commands (same project root):

```sh
outputs/cnc-shield-spacing/run.sh check_reopen.py
outputs/cnc-shield-spacing/run.sh engagement.py
outputs/cnc-shield-spacing/run.sh continuous_bounds.py
outputs/cnc-shield-spacing/run.sh parent_motion.py
```

The continuous bound reuses the attested input's elbow audit and must be updated against a different eventual elbow model. Always rerun collision/preservation validation after applying to that latest input.

Tested candidate SHA256: `13fb0965d904e1089c2e5e0ec5e759fbf060d782a2ef4188f370036c88dd0adc`.

`continuous-shell.json`: passed, ten exact collision pairs using conservative complete 360° chassis-rotation cylinders enclosing BOTH shield envelopes and all added mount material, against actual left/right shell solids including collar/gear. This extends the sampled shell tests to continuous chassis rotation.

`parent-motion.json`: passed at chassis 0°, 23°, -60°, 120°; both shield global placements equal Pendulum global placement × local placement with zero matrix error.

`engagement.py` uses `unchanged-shield-local.brep`, extracted without shape scaling from the attested source. It includes the actual saved 1.6 mm substrate and 69×51.4 mm raised top region, rather than substituting a full cuboid for latch-contact validation. Service sweep boxes and rotation cylinders conservatively enclose this geometry.

Exact runtime/dependency locations and all commands are in `report.json`. `delivery.zip` contains the candidate, shield-only scripts, declared BREP domains, and final reports; it contains no copied input model or unrelated elbow outputs.
