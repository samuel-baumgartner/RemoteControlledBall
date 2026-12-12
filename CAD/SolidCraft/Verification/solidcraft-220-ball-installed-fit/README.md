# Ø220 ball installed-fit audit

The delivered archive is the pinned 563-body model. It retains the signed eight-drive controls, stock fastener roles, screwless shells, circulating operating belts and indexed bench belts, generic 6 mm WS switches with 0.39 mm actuation, both 80 mm pack leads, and one 33 × 18 mm Mini560. The two pilot extensions in this package are exact scratch trials. [Model](internal/Ø220-Ball.sc) · [Proof ledger](proof-ledger.json)

## Screw interfaces

All ten saved positive intersections are in the shafts. The complete small-cylinder probes find zero occupied core volume in eight. Those eight remain radial engagement candidates that need actual hardware evidence.

| Screw | Exact approach-side center material, Z (mm) | Tip Z (mm) | Supported underhead finding |
|---|---|---:|---|
| Battery mount | −52.85849 to −52.50000 | −49.11 | 8.30033 mm² saddle bearing area |
| Shield 2 mount | −75.70000 to −73.75000 | −70.60 | 0.050 mm gap to tray and 0.080 mm to frame |

Both tips reach the original 2.36 mm diameter cylindrical pilot. The battery tip is 0.460 mm short of the next centerline material. The centerline floor measures 1.30 mm through the observed interval. Shield 2 has clear centerline past its installed tip through the measured window. Shortening either screw enough to avoid its first axis obstruction would leave zero reach into the existing pilot.

The matching-radius scratch extensions remove 0.65148 mm³ and 4.12583 mm³, respectively. Both clear the guarded pilot core and retain original pilot overlap lengths of 3.316 mm and 3.076 mm in the measured bands. The radial walls have interruptions even at the 0.10 mm test thickness. The deliberately short approach cuts leave 0.31231 mm³ and 1.91858 mm³ of core interference. Check real screw major and minor diameters, plain shank and runout, tap lead and drill-point clearance, bearing seat, supported wall, thread engagement and pull-out under load before committing either cut. [Measured sections](receipts/interfaces-exact.json) · [Scratch trials and controls](receipts/pilot-trials.json)

Stage B and D readbacks return exactly at the saved stations. The full translation sweeps cover five withdrawal and parking legs and their inverses against the named frame, shell, loaded-tray and wiring peers. The installed shaft-envelope crossings persist in the relevant withdrawal leg after either pilot trial. The geometry covers the saved translations and leaves physical unthreading open. [Screw routes](receipts/service-exact.json) · [Stage B](receipts/service-B.json) · [Stage D](receipts/service-D.json)

## Installed peer coverage

The census covers 158,203 current pairs, including 143,380 material pairs. Of the 129,842 former passes, 119,863 rebind by both operand recipes, installed laws and native readback. Another 8,978 have a changed recipe, feature binding or operating law, and 1,001 have an inactive or replaced operand. All active matching recipes and laws met the native readback tolerance. The current independent screen records those pairs individually.

Of the 97 former installed pure ShellRoll crossings, 64 are now clear, 30 remain open, and 3 have an inactive or replaced operand. The expanded shell scope certifies 115 full-roll pairs, including 99 installed material pairs. The GArm crop checks resolve all 94 former failures with 84 guarded separations, 6 nominal contacts and 4 overlaps. The bounded drive scope examines 90 pairs and records 11 native-pose-qualified positive witnesses.

Each census row carries stable feature IDs, relative commands and period or interval bounds, former status, and current evidence. WS is evaluated over −90° to +90°. The other seven commands span all real values modulo the exact per-pair periods at the saved Operating service settings. The command algebra defines the CAD pose domain. Physical reach, strength and operating loads require hardware evidence. [Current census](pair-status.tsv.gz) · [Operand correspondence](receipts/current-inventory.json) · [Exact geometry sources](source-map.json)

The guarded meridional cylinders and exact annular clips cover the right frame against the recovered right shell over 0–360°. The left frame to left shell still has open slabs. Per-operand correspondence also carries 31 continuous right-shell proofs with independent HandR, PitchR or SideR motion. Another 29 combined right-shell material pairs remain open. The combined-drive search uses the current relative law after common outer moves cancel and reuses archived cells only with dual operand correspondence. Positive intersections have actual command witnesses. Open cells stay visible even when individual poses clear. GArm results retain measured separation, contact and overlap as distinct dispositions.

HandL still has a blocked journal and indexed-belt release path. Mini560 still has a connected lead crossover. The clean baseline replay matched all eight source receipts, including G and H, and 42 exact BREP files. [Baseline replay](receipts/baseline-replay-exit.json)

## Reproduce on pop-os

```sh
./run.sh --verify
./run.sh --replay
```

Verification pins the model, both upstream packages, source files and SolidCraft 0.51.2. Clean replay creates a private scratch workspace, reruns the current native and exact CAD scopes, and compares the pair table, receipts and witness geometry. [Input hashes](inputs.sha256) · [Delivery hashes](SHA256SUMS)

The detached clean replay on pop-os exited successfully after matching 158,203 census rows, 110 receipts and 23 exact BREP files. [Replay receipt](receipts/completed-clean-replay.json)
