# RemoteControlledBall Newton CPU bootstrap

Root: `/home/oliver/.t3/projects/remotecontrolledball-cad-validation` on pop-os.
Owned paths: `newton_setup/` and `outputs/newton-bootstrap/`. No commits, worktrees,
existing CAD/tool edits, firmware edits, driver changes, or unrelated process changes.

The source and results are also retrieved into the laptop project at
`/home/cybersaemi/projects/RemoteControlledBall/`. Heavy dependencies stay installed
on pop-os. `bootstrap.sh` and `run_checks.sh` check the host before doing work so
they cannot accidentally start the workload on the laptop. The lightweight local
checks are `python3 tools/newton_source_inventory.py Ball_v8_spatial_elbows.FCStd`
and `python3 tools/test_export_esp_policy.py`.

## Inputs and provenance

Frozen read-only input: `outputs/newton-bootstrap/input/Ball_v8_spatial_elbows.FCStd`.
SHA256: `43a5ffacc8e72ce67196d06012e34101991221c052ada8959bb5f038d1630dc5`.
Copied from `outputs/spatial-elbow/`, stable spatial-v1. Newer drive/cord candidates
exist but concurrent hardware work is not treated as stable. Original saved input is
retained locally but excluded from the deliverables tar. Restore a matching file and
check `input/SHA256SUMS` before re-exporting. `input/kinematics.json` is bundled.

`incoming/` contains parent-provided source context. No historical execution commands
in these files were run. The actual export opens the saved BRep without recompute or
save. `inventory.json`, `Params.json`, `Motion.json`, and `cad-pose-reference.json`
record the inspected saved model. No proxy geometry generator is run.

The intended hierarchy is reconstructed independently because spatial-v1 has a known
chassis-group attachment defect: floating shell -> chassis X -> swinging cradle -Y;
chassis -> each shoulder X -> spatial elbow axis -> distal forearm X. The battery
is fixed in its chassis bay, matching its saved label `Battery (fixed, flat in the bay)` and static Placement. The object
named BatteryCase is the separate swinging weight cradle, not that battery bay; BatteryCase and WSMotor Placement expressions use `-Motion.swing`.
All link frames have neutral CAD-aligned axes; elbow origins are actual pivot points.
This validates the intended kinematic contract, not the buggy grouping's motion.

`manifest.json` records every selected final solid, CAD name, mass source, COM,
full COM inertia tensor in SI units, link membership, and mesh path. Containers and
Boolean predecessor features are excluded. GElbow's two large motor solids per side
are each counted once at .22 kg; the four original motors retain legacy .28 kg.
Motor mass is distributed uniformly over its CAD representation. Small inboard
transmission pieces are lumped to chassis, without rotor/gear rotational dynamics.

Mass sources: current audit's effective print density rules (.553 frame, .92 cradle,
.734 caps, .85 other; .9 pinions g/cm3), legacy V2 shell slicer masses and hardware
BOM, current 3g coin rule, and .22kg added motor rule. All are ESTIMATES, not bench
measurements. Two current shield representations use inherited 40g each. Legacy shell
slicer masses may not match current geometry. Wiring allowance and unselected small
fasteners are not added. Several small internal compound materials remain approximate.
Do not claim this is a complete measured BOM.

## Host and versions

AMD Ryzen 5 2600 / 12 logical CPUs, 16GiB RAM (already substantially occupied),
AMD Ellesmere Radeon with 8GiB VRAM. No NVIDIA GPU/driver or CUDA device.
`machine.txt` records host inspection; `render.json` records isolated Xvfb Mesa
llvmpipe rendering. Software renders demonstrate appearance only.

Python 3.12.3; Newton 1.6.1; Warp 1.17.0; PyTorch 2.11.0+cpu.
Isaac Lab v3.0.0 archive (internal installed package versions: isaaclab 28.0.0,
isaaclab-newton 9.1.4). Upstream archive SHA and frozen complete package list are
in `newton_setup/`. Its source pyproject pins Newton 1.6.1, so newest Newton 1.8.0
was not substituted. Upstream install docs specify Python3.12 and default CUDA13
with Linux driver >=580.65.06. CPU torch + Newton's explicit MuJoCo CPU solver are
used here; no full Isaac Sim, RTX renderer, teleop or vision stack was installed.

## Commands (run from project root)

Existing reusable environment: `newton_setup/.venv`.

```bash
# Recreate user-space dependencies on a CPU host:
bash newton_setup/bootstrap.sh
# CAD export using already available FreeCAD 1.1.4 py311 runtime:
PYTHONHOME="$PWD/reports/v9-resume/deps/squashfs-root/usr" \
 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
 reports/v9-resume/deps/squashfs-root/usr/bin/python newton_setup/export_cad.py .
# Build asset, Newton/Isaac checks, bounded RL, policy export, isolated rendering:
bash newton_setup/run_checks.sh
```

The bootstrap archive contains Isaac source only and is hash checked. `requirements-cpu.lock`
contains exact installed versions; editable Isaac packages are separately installed
from that archive. No system configuration is changed. FreeCAD is an existing shared
runtime, not included in the package; it is required only to regenerate meshes/masses.

On a future ALREADY supported NVIDIA host, use the pinned upstream v3.0.0 environment
and its documented `uv` installation. Set Newton finalize device to `cuda:0` and remove
`use_mujoco_cpu=True`; use the unmodified Isaac Newton manager (not `cpu_manager.py`).
This CUDA path is prepared by version/provenance documentation, NOT GPU validated here.
The RL harness intentionally remains CPU bounded. No automatic provisioning or driver install.

## Executed checks and interpretation

- MuJoCo import: 10 bodies including world, floating base, 8 hinges/actuators.
- Mass summed from 105 solids matches imported MJCF; all link inertia tensors positive
  and satisfy physical principal-moment inequalities. Estimated total 3.040716706kg.
- Six nonzero shoulder/elbow/fold poses: FreeCAD Placement composition vs MJCF tip
  positions agree to 2.37e-12m. No CAD recompute or collision Boolean run was needed.
- Newton CPU gravity/contact: 5000 steps at .002s; shell ends z=0.09733865m;
  finite state, max final body speed component 0.74189 (linear/angular mixed units).
  This is a finite settling smoke, not proof of complete mechanical stability.
- Every Newton joint: finite 100-step bounded-effort smoke, <=.3Nm. Requested speed
  is bounded .5rad/s with positive-work cutoff; external loads can backdrive faster.
  Extra same-asset native MuJoCo servo smoke is reported separately in checks.json.
- Isaac Lab: native MJCF ModelBuilder registered with SimulationContext; 100 finite
  CPU steps. No USD conversion needed. `cpu_manager.py` explicitly bypasses contact
  reporting buffer allocation because pinned Newton CPU get_max_contact_count raises
  NotImplementedError. Physical contact remains native MuJoCo. No contact sensor
  support, scene/USD articulation API, or full DirectRLEnv integration is claimed.
- Earlier import with self-collision disabling suppressed floor contact and fell through;
  final import keeps filtering enabled and uses explicit masks for ground-only contacts.
- Ground shell contact is analytic sphere radius .0975m, arms use small capsules;
  visual meshes never become encompassing internal collision hulls. Robot internal
  self-contact is excluded; this is not a CAD collision/strength validation.
- Balance: S=13.74467kg mm and lean approximately -67.96352/+66.10436deg under current
  attributed model. Earlier practical S=23.32, -51.70/+51.72deg is a different revision
  with different arm motor/steel/printed masses. Difference remains explicit; no fit to
  force agreement. Lean assumes free pitch equilibrium and CAD ±90deg swing, without
  dynamic/collision validation. Corrected fixed moment (x,y,z) is
  (-0.61508350,-23.38756483,+1.17973743)kg mm; swing moment is
  (+0.00004201,+17.62743902,-13.65919978)kg mm. The explicit attachment gate
  confirms Battery=chassis, BatteryCase/WSMotor=swing. `checks.json` records all gates.
- RL: four independent Newton CPU models, deterministic reset check, 768 transitions,
  three small policy-gradient updates. Reset max error is 0; all three finite update losses are
  -0.02122653, -0.05919269, -0.06182662. Finite optimization verifies plumbing only.
  No trained driving, turning, staircase, robustness, or transfer claim.
- Deterministic mean actor saved in policy.json/header; identity frozen normalization,
  tanh output and [-1,1] bounds. JSON vs PyTorch max error 1.26660e-7 (32 inputs); actual C++11 header compiled
  and tested on 40 inputs, max error 1.19179e-7 vs JSON / 1.19219e-7 vs trained
  PyTorch actor. Checkpoint/JSON/header hashes checked together. Parent exporter provided
  separately; no firmware motor interface is installed.

## Action and sensor contract

50Hz control, 500Hz physics. Actor actions: two normalized requested velocity channels
for relative chassis/shell X drive and -Y swing, scaled to .5rad/s. Arms held near zero
by ideal bounded servo. .3Nm effort, damping, servo law, torque-speed curve, friction,
transmission efficiency and shoulder ±90deg limits are placeholders requiring hardware
validation. Elbow/fold CAD limits 0..50/-35..35deg are geometric, unpowered limits.
Main CAD ratio60/20=3 and shoulder105/15=7 are provenance only; generalized link-side
actuators idealize gears and disconnected tendon transmission. Low-level servo uses
privileged simulated joint state as an ideal actuator approximation; actor never sees it.

Actor input: four chronological history frames, oldest first, each pitch/roll radians,
8 requested/count-based joint positions radians and previous two actions (48 values).
Full order in policy.json. Counts are integrated commands, NOT encoder measurements.
No gyro, exact joint/shell velocity, heading, or ground speed enters actor. World-Y
speed is privileged reward/evaluation only. Endstop pin/motor mapping is not known,
so endstop channels are not yet used. Current firmware is ESP8266 despite newer
ESP32-S3 hardware plan. Nothing was flashed or edited.

Virtual IMU uses chassis point acceleration minus gravity (specific force), including
COM-to-mount lever via point velocity. Mount translation/rotation are configurable in
sensor_config.json and UNCALIBRATED. A 21Hz one-pole DLPF approximation precedes
pitch=atan2(-ax,az)+65deg wrap, roll=atan2(ay,abs(az)), wrapped EMA alpha.2.
50Hz finite differencing, startup transients, absent sensor noise and approximate DLPF
mean this is NOT firmware-faithful acquisition. Accelerometer effects of motion are
included; it is not a true-orientation sensor. Reset currently zero-pads history.

## Deliverables

`/tmp/newton-bootstrap-deliverables.tar.gz`: owned scripts/config/locks, asset+OBJ
meshes, provenance/input hashes (not full CAD), checks/logs, render PNGs, trained-smoke
checkpoint, exported JSON/header and parent exporter. Excludes venv, source download,
full Isaac source, full project and full CAD. Dependencies and frozen CAD remain here
for reuse. No full-project snapshots were created. SHA lists support parent retrieval.
