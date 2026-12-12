# V7 functional CAD

Status: **PROMOTED**. `Ball_v7.FCStd` is the exact validated final file below. Corrected-checker replay completed42,361 pair checks with zero unexpected interference. Independent fresh-start GUI, colors, motion controls, neutral restoration and camera checks passed in `validation_v7/parent_ui_20261031T205530` (root job `20261031T205530-ae5f14bfaff8`).

Final neutral candidate: job `20261031T205106-a221b367de8d`, `Ball_v7.FCStd`, SHA-256 `f7e617c750cecf9fbd97c86da9b6840e61094bb70c3193e4ecb0721bffe65dd9`. Generator: `generator/ballgen7_functional.py`, SHA-256 `08e3fd6e7e7510ec084043d8fa29ddebbebf9686621cd4fceea4ef5629102282`. Corrected collision checker: `tools/parallel_collision.py`, SHA-256 `45ee0ace6d5c2ce55dd30e97ec2bb0603ac7390f9f22f461970195d8d0c941ff`.

The pre-change source is backed up as `backups/Ball_v7.before-functional-20261031.FCStd` (SHA-256 `53b605d4d16474ec302fc95d89216418535f2aceca65d958dc54487c4c25748f`). Original `generator/ballgen7.py` remains unchanged. Heavy generation, collision tests and rendered GUI checks use the existing shared AWS host through `remote-work`.

## Preserved interfaces and controls

The already printed V2 shell halves and 60-tooth ring are unchanged. The existing current-V2 bearing interface is **8 × 22 × 7.5 mm**, with seat fit0.1 mm and shaft fit0.05 mm; the printed pole seats remain24 ×5 mm. No catalogue bearing replaces the user's existing interface.

V7 gearing remains75:15 = **5:1** for each side arm,60:20 = **3:1** for the main drive and51:15 = **3.4:1** for weight shift. Firmware must use the V7 arm profile rather than V8's7:1 profile.

Use the document-root `Motion` VarSet: `arm_angle_r`, `arm_angle_l`, `swing`, `shell_angle`, `chassis_angle`. Each arm drives its gear, shaft, extension, arm, spacer and retainer together; its input pinion and actual motor shaft turn at−5:1. The main gear, shaft and grub follow `3 × (shell_angle − chassis_angle)`; the tooth profile retains only its neutral phase, avoiding a second rotation. The complete WS cradle, motor, coins and covers follow `swing`.

Rigid internal parts belong to `Pendulum`; shell-mounted bearings/adapters belong to `ShellAssembly`. Document-global parameter links prevent regrouping one part from stealing Params and all dependent parts. Static Params has no backlink to Motion. Only the three WS hub/bore/grub builders depend on live swing geometry. Saved geometry caches carry the exact generator hash; parameter edits, manual touches, source changes and invalid caches still regenerate normally.

## Mechanical repairs

- Side motor lids have real feet stopping0.2 mm above the motors. Driven gears have thrust collars0.3 mm from the caps. Each cap uses three DIN7984 low-head M3x10 screws into joined frame bosses at90°,180°,270°; the former positive-Y station interfered with the moving cradle.
- Side pinions have M3x5 grub screws and2.5 mm pilots. Their centers are xg0−1.5 so the complete screw tips meet the actual D flats without touching the preceding round shaft. The main pinion uses M3x6 and the WS pinion M3x4, with their D bores matched to actual transformed steel.
- Trapping integral extension heads are replaced by removable M3x10 screws and OD9/ID3.4 ×0.8 mm washers. OD10.5/ID8.2 ×6.3 mm spacers bear on the bearing inner races and limit nominal axial float to0.2 mm. Bearings and arms pass over the headless extensions.
- All NEMA shafts retain the original23.5 mm length. WS motor Y moves26→19.5 mm and battery Y4.5→−0.3 mm, leaving0.3 mm bay/motor clearance while fitting the actual printed equator collar. A sphere-only clearance test missed that collar.
- Upper coin cups receive connected webs outside their bores. Six removable covers catch external grooves; coin centers and counts stay unchanged. Cover backs at Y33.2 mm clear fixed switch heads ending at33.0 mm. The step-down PCB stand moves to `stepdown_d=68.5` to clear the complete swinging cradle.
- The formerly floating upper main-motor lip is rooted on a transverse1.2 mm leaf above the CNC board. Its fixed end and lip have positive material overlap. The obsolete severed main cable raceway is removed; all three actual winders remain. Route the main cable directly from its winder to the CNC board.
- Frame inputs use a checked sequential union without refinement. Only sub0.1 mm³ Boolean crumbs, capped at0.1 mm³ total, may be discarded; larger disconnected functional material fails validation.

## Assembly sequence

1. Prepare the2.5 mm printed pilots for the specified M3 screws. Leave shells, output gears, caps, lids, main module and fixed WS sun gear off.
2. Drop bare side motors vertically through the hatches. Fit their input pinions axially and tighten the M3x5 grubs from above while the main module is absent. The right-side driver crosses an already installed main gear.
3. Outside the frame, fit the main pinion and tighten its M3x6 grub. Insert the complete module FROM local−Y/world(0,−0.766,+0.643), angled front/top, moving TOWARD its seat along(0,+0.766,−0.643). Spread the two retaining lips and release them behind the flange. Later axial pinion fitting is blocked by the pole housing.
4. Insert side output gears/shafts from their poles. Install caps with three DIN7984 low-head M3x10 screws each, then snap in the side motor lids.
5. Outside the frame, clip the WS motor into its cradle, fit its pinion/M3x4 grub, load the coins and fit all six covers. Slide this complete module onto the bare frame stub FROM+Y, moving−Y toward the seat. Press the fixed sun onto its D key last until the split ridge catches the stub groove. Withdraw the cradle before servicing covers behind fixed switch heads.
6. Fit the fixed battery and electronics after tightening motor grub screws.
7. Fit existing V2 bearings and printed adapters; close the unchanged V2 shells around the mechanism.
8. Fit thrust spacers, keyed external arms, OD9 washers and axial M3x10 retaining screws. No bearing or arm passes an integral retaining head.

Metal additions: six DIN7984 low-head M3x10 cap screws (head envelope no larger thanØ5.6 ×2.2 mm); two low-head M3x10 arm screws and two washers; two side M3x5, one main M3x6 and one WS M3x4 grub. Two thrust spacers and six coin covers are printed.

## Printing

Export final terminal physical parts from the validated file: `PendulumFrame`, `BatteryCase`, `GArmPlateR`, `WSGearPrint`, `MainGear`; both `GArmGear`, `GArmPinion`, `GSideExt`, `GArm`, `Cap`, `GArmLid`, `GPoleAdapter`, `GArmSpacer`; and `GCoinRetainer0` through `GCoinRetainer5`. Reuse the printed V2 shells/ring. Historical `print_v7` exports are stale. Construction unions/cutters, obsolete `GAxleClamp` helpers and modeled metal/electronics are not print parts.

The frame prints x-up and cradle face-plate down. Input pinions print gear face down/hub up; driven gears print inboard face down/shaft up. Extensions print along x/threaded tail up; arms outer face down; coin covers disk-down; spacers flat. The transverse latch leaf, cup webs and cap-boss areas starting above unsupported space need slicer supports. Inspect bed-oriented slices before printing; no floating tip is claimed to be self-supporting.

## Evidence and practical limits

The final corrected replay is `_v7_replay.py`, job `20261031T205106-a221b367de8d`, and passed all42,361 pairs with zero unexpected interference. Durable summary: `validation_v7/final_validation.json`; complete measurements and images: `validation_v7/corrected_replay_20261031T205106/`. It checks all fitted parts, actual output and full input rotations, WS every3° including internal moving pairs, fractional main mesh, actual steel contacts, staged insertion/tool paths, individual screw engagements and positive withdrawal restraints. Worker failure/timeout is incomplete and cannot pass. Only explicitly named thread, snap and endstop contacts with measured bounds are accepted.

Earlier collision results used a helper that could miss fully contained compounds and are superseded. Earlier jobs remain geometry/provenance evidence: `203348-e21ff2580c98` reconstructs the final68.5 frame/PCB while preserving48 unaffected terminal BREPs exactly; `200843-7f18bca1a307` generated that68.5 checkpoint. All job IDs here carry the `20261031T` prefix. Original/V2 shell geometry, current-V2 bearings, connected solids and GUI color persistence were checked independently. The camera is placed outside the complete assembly and saved/reopened with positive clipping planes and a correct orbit focal distance.

At±90° the cradle intentionally depresses only the modeled round switch plungers by nominal0.4 mm; rigid switch bodies must remain clear. Actual switch travel needs physical confirmation. Main lips, motor clips, coin-cover fingers and fixed-sun snap need a fit test in the chosen print material. CAD does not establish plastic strength/fatigue, motor torque, wiring or electrical operation.

Cap screw heads are explicitly limited toØ5.6 ×2.2 mm by the model; use the specified DIN7984 low-head screws. An unspecified standard socket head may be taller and is not the validated cap hardware. The external arm-retainer head is modeled to the same envelope.
