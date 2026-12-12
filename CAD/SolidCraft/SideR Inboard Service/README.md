# Ø220 Combined V5 SideR service

[Open the combined V5 candidate](Ø220-Combined-V5-SideR-INBOARD.sc) in SolidCraft 0.51.2. The [earliest native checkpoint](Ø220-Combined-V5-SideR-CHECKPOINT.sc) contains the original frame and independent service controls for exploring the initial alternatives. The final archive embeds its geometry and starts at the V4 operating index.

## SideR service

Stage E keeps the shoulder and both nested right output shafts seated. Support the case and remove the original keeper and its two screws. A fork enters the stock pinion’s 1.80 mm groove, moves it **−X8.2 mm** along its indexed D shaft and holds its phase. Retract the intact motor **−X4 mm**. Lower the motor, rotor, pinion, fork and two-piece cradle **−Z55 mm**, shift them **−Y24 mm** around the battery and continue **−Z65 mm**. An optional **+X110 mm** escort transfers the packet to the outside bench tray. Run the same configurations in reverse. [Forward and reverse controls](service-map.json) · [Continuous rigid proof](receipts/inboard-service.json) · [Native edit, reopen and restore](receipts/inboard-native-readback.json)

The right frame retains its stator-side lobe and uses an upper web around the shaft and fork corridor. The web joins both stock roots before the lower corridor is cut. The positive-Y leg steps inboard to clear both stock Hand terminal anchors. The fabricated member sections measured in CAD are **20.250**, **8.085** and **24.750 mm²**, with positive root overlaps of **83.634** and **198.735 mm³**. The assembled right frame is one valid solid. All installed fastener designs carry over. Structural capacity and keeper, fixture and screw retention require physical qualification. [Native and portable feature map](source-id-merge-map.json) · [Geometry and protected interfaces](receipts/inboard-qualification.json)

The original V4 stop remains a failure control. At −X6.4 mm the stator and frame share **201.771 mm³** across the original **42.3 × 9.0 mm** section. The V4 −X8/−Z3 mm counterfactual catches the rotor by **45.340 mm³**. Keeping the first V5 drop straight would catch **2,382.265 mm³** of the parked battery and **23.035 mm³** of its saddle. Early bay transfer and the tested parallel, tilted and split-shaft alternatives are recorded in the ledger. [Original topology witnesses](receipts/v4-side-e-witness.json) · [Straight-drop control](receipts/motor-sweep.json) · [Proof ledger](proof-ledger.json)

## Integration status

- The original screwless shell parks, Shield 2’s −Z42/−Z90 stow, the battery’s −Z65 escort with both 80 mm leads, frame 753’s battery relief and Steck’s −Y11/+Z55 geometry carry over. The installed drive timeline and the eight engaged Pitch gear imports match the source for all four certified meshes. The stepped web clears the two nearby right relay envelopes by axial or conservative radial bounds. [Retained interfaces and detached-bench motion](receipts/inboard-qualification.json)
- F–H have fresh conditional landmark checks after the V5 E pose. Both actual connector contacts still need electrical release before tilt. The converter guide and board terminations require hardware evidence. The combined candidate retains the V4 W/S operating interference at +33.75°. The independent W/S feature set stacks on the V4 battery-relieved left frame as one valid solid. Combined mixed-drive qualification remains open. [Proof ledger](proof-ledger.json) · [W/S stack result](receipts/ws-stack.json)
- The separate loaded-bay branch retains the supported +X16/−Z100/−Y180 mm path and the detached Main/Hand/Pitch bench order. Preparing that branch still requires getting the original right Hand upper jaw out. Each M1.2 screw enters the frame by **0.146 mm³** at the tested +X1.45 mm pose. The jaw enters the captive hub on the tested axial and dogleg trials. The conditional outboard SideR archive retains these findings for diagnosis. [Exact shoulder preparation blockers](receipts/shoulder-prep.json) · [Outboard trial archive](Ø220-Combined-V5-SideR-REVIEW.sc)

## Verification and replay on pop-os

```sh
./run.sh --verify
./run.sh --replay
./run.sh --replay service
./run.sh --replay drives
./run.sh --replay stack
./run.sh --replay full
./run.sh --apply-right-frame CURRENT-RIGHT.brep NEW-RIGHT.brep
```

Apply the web and shaft corridor to the existing keeper-relieved right frame in indexed world coordinates. Verify checks the exact V4 files and their delivery manifest. The unmodified V4 runner flags four W/S inputs resealed by the independent W/S work. The V5 runner verifies the current W/S seal independently and requires that exact legacy mismatch signature. Replay uses private scratch and pinned CAD runtimes.
