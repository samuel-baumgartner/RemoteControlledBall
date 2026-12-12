# Ø220 Ball connected Mini560 service

Open [Ø220-Ball.sc](internal/Ø220-Ball.sc) in SolidCraft 0.51.2 on pop-os. The archive opens on **Operating**. It retains the original shell geometry, eight signed drives, generic 6 mm switches with 0.39 mm stroke, one 33 × 18 mm Mini560 and both 80 mm pack leads. The original **Service** and **Service with tilted pack** rows retain the conditional separated sequence. [Source map](source-map.json)

## Connected G and H

1. Complete the previous mechanical and battery service steps with the drives at neutral. Expose the converter and support the tray. Remove the two original tray mounts in the established order. The right driver envelope is Ø1.90 mm with a 0.020 mm nominal guarded gap. The right shell stays at +X133 mm withdrawal.
2. Select **Service G checkpoint | 00 prepared neutral** after parking both mounts. The occupied wire solids match the installed branches at the moment of release. The two upstream sections per side stay fixed. Each set of five tray-side jackets and three formed pad-exit solids stays on the original tray datum. A reaches IN− at 161.999370 mm. B reaches IN+ at 161.831541 mm.
3. Support the tray through checkpoints 01–08, which show the +Z6 mm, +Y2.2 mm and final +Z4 mm legs. The tray uses the original key, keeper, guides and screws. Each row shows one connected route per side. The SolidCraft selector changes between discrete checkpoint geometries. The intervening motion follows a nonlinear, constant-length analytic R8 route. [Pose generator](pose.py)
4. At checkpoint 08, slide the receiver from `Mini560ReceiverOffsetX = 34 mm` to `0 mm` with `Mini560BenchLiftOffsetZ = −0.12 mm`. Then raise the receiver and channel to `0 mm`, or select **Service G/H checkpoint | receiver seated** to review the seated datum. Nominal tray pads react in +Z, and the right stop provides an X reaction. The channel supports the receiver beam. The receiver and channel add zero modeled screws.
5. With the receiver seated, run the stock indexed H controls in order. Bring the fork in −Y155 mm, lower it −Z5 mm, bring both fork screws in −Y205 mm, back off the clamp +Y3.6 mm, park the driver +Y260 mm and withdraw the WS packet +Y110 mm. On its WS bench withdraw the fork screws +Y38 mm, park them −Z20 mm, lift the fork +Z12 mm and escort it +Y48 mm. Reverse these transactions, lower the channel, slide the receiver out, follow G in reverse and resecure the original tray mounts.

## Evidence

The neutral handoff binds the guard to the installed route and actual opened-shell datum. The analytic interval proof covers 464 guarded cells and their inverse at Ø3.7 mm. Its minimum positive interval lower bound is 0.00000812 mm. The exact replay binds each native checkpoint’s tube surfaces and end caps to the analytic geometry and checks the changed peers using the measured H ramp origins. The native replay records the whole archive checkpoints, actual control motion and Operating restoration. [Proof ledger](proof-ledger.json) · [Native handoff](receipts/handoff-native.json) · [Exact neutral comparison](receipts/handoff-exact.json) · [Native replay](receipts/native-replay.json) · [Exact replay](receipts/exact-replay.json)

The certificates apply to the sealed archive, the discrete checkpoint poses and the separately computed analytic trajectory. Changing the tray offset in SolidCraft moves the tray and formed ends while the saved flex spans stay fixed. The native replay demonstrates this with a +0.25 mm Z edit. Manual pose, wire or fixture edits require a fresh geometry check before using the evidence.

The M3 tray mounts and original keeper remain. The external channel still needs a grounded bench fixture with a validated load path, stiffness, lift and retention. Physical checks remain for clearances and print tolerance, board key and pad polarity, real driver and recess dimensions, nominal guide grip, bend fatigue, solder strain and lead strain relief, and any Mini560 output lead escort. The existing battery and Steck electrical procedures still apply. The separated sequence requires the qualified polarity-preserving disconnect and appropriate electrical isolation. HandL closed-belt removal remains open.

## Verify and replay

Run `./run.sh --verify` and `./detached.sh --replay` on pop-os. The detached command prints its private scratch directory. The worker writes `exit.json` when it finishes. The bundle carries the clean [exit receipt](receipts/completed-clean-replay.json), [replay log](receipts/clean-replay.log) and [SHA-256 manifest](SHA256SUMS).

To generate an intermediate pose in private scratch, source the archived SolidCraft setup in the bundle directory and run `occt "$PWD/pose.py" LEG FRACTION "$SC_RUNTIME/pose.json"`. Legs are 1–8. Fractions run from 0 to 1 in the forward direction. The inverse uses the same pose set in reverse.
