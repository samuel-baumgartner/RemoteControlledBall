# Ø220 Ball supported-service checkpoint

Open [Ø220-Ball.sc](internal/Ø220-Ball.sc) with SolidCraft 0.51.2. The archive uses the accepted operating design with the generic 6 mm switches and 0.39 mm stroke, the 33 × 18 mm Mini560, both 80 mm pack leads, and all three saved configurations. The arm audit, installed-fit audit, signed controls and right service path bind to the same archive bytes. The saved Mini560 sequence uses the existing conditional electrical-separation gate. [Proof ledger](proof-ledger.json) · [Archive and inherited replay binding](receipts/bindings.json) · [Native modes and signed controls](receipts/native-modes.json)

## Mini560 connected service

The trial frees both flex spans after section 02. Sections 01 and 02, the five jacket sections at each tray guide, and the formed pad exits carry their actual source geometry. The variable spans use independently placed corners and tangent R8 fillets. Lead B retains its distributed four-arc reserve. The length solver keeps the installed 161.999 mm A and 161.832 mm B cut lengths. The tray follows +Z6 mm, +Y2.2 mm, then +Z4 mm. Reverse follows the same pose family. [Route controls and recipes](receipts/Mini560-lanes.json) · [Exact station results](receipts/Mini560-lanes-exact.json) · [Interval results](receipts/Mini560-continuous.json)

The nine exact poses have zero positive wire overlap with placed peers and a minimum recorded interlead separation bound of 0.0268 mm. The eight motion legs and their inverse are covered by 464 guarded intervals with a minimum clearance lower bound of 8.12e-06 mm. The receiver clears its +X-side insertion and seating, with 1.000 mm clearance by X bounds to the parked right shell. All 32 checked H sweeps clear with a minimum reported interval lower bound of 0.100 mm. [Parked padded lead A](geometry/Mini560-lanes-08-A.brep) · [Parked padded lead B](geometry/Mini560-lanes-08-B.brep)

The receiver approaches from +X with its support pads 0.12 mm below the seated datum. It rises onto the short-park tray underside and uses the existing lateral-stop geometry. Its outboard beam bears on an external bench channel. The trial uses the installed tray guides and adds no screws. [Receiver BREP](geometry/Mini560-outboard-park-receiver.brep) · [Bench channel BREP](geometry/Mini560-outboard-bench-channel.brep) · [Approach, reactions, and H tool sweeps](receipts/Mini560-park-support.json)

## HandL closed belt

The trial grants the four topology crossings open, checks the source-positive disk with the indexed belt, and moves the lower timing seat, lower journal and bearing halves on the same datum as the indexed 92T belt. A second packet adds the upper journal and upper bearing halves. The keyed lower support carries the source bearing strip with the packet. The accepted anchor runs through its archived +Y30 mm release and reverse, and the trial proposes zero additional screws. [Native packet operands](receipts/HandL-native-operands.json) · [Exact packet and keyed support checks](receipts/HandL-packet.json)

The granted opening removes 6.274 mm³ across the four crossings. At −Y0.25 mm, the stock packet's belt and lower journal share 5.196 and 2.133 mm³ with the frame. The keyed support preserves all four measured lower-journal reactions. Its seated tongue shares 0.00340 mm³ with the indexed belt, and the co-moving belt still shares 4.307 mm³ with the frame at −Y0.25 mm. The keyed support remains a trial while seated clearance, positive X shear reaction, packet retention, tool access and the full escape path remain open. [Support BREP](geometry/HandL-keyed-lower-support-trial.brep) · [Seated belt witness](geometry/HandL-key-HandLPart010-seated-common.brep) · [Keyed packet frame stop](geometry/HandL-keyed-lower-01-strongest-stop.brep)

## Replay and remaining checks

Run `./run.sh --verify` and `./run.sh --replay` on pop-os. The clean replay reopens the full default archive, checks two signed drive settings on each of its three rows, restores the staged G/H controls, and compares the native readbacks and focused source and obstruction controls. [Replay exit](receipts/completed-clean-replay.json) · [Replay log](receipts/clean-replay.log)

Native connected G/H implementation and reversible HandL escape remain open. The CAD evidence preserves the stock operating controls. Physical checks remain for bench attachment and stiffness, key and print fits, preload, Mini560 solder and lead strain relief, plus keyed electrical separation for the saved G/H sequence.
