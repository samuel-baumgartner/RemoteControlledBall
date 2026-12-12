# Ø220 V2 v120 clash merge

The later assembly is [Ø220-V2-Current.FCStd](/home/cybersaemi/projects/RemoteControlledBall/Ø220-V2-Current.FCStd), SHA-256 `6eea3b624a25a3791917d132c51f233b4355d1d985f4105b027dc2edfffd1416`. Its frame, battery screw, and saddle are this file's solids with material removed and none added. The drawer, shield stock, and second battery screw are the same solids. The beam and SideR keeper are the same bytes. Its Steck seat is `(0, −14, 0)`, and `HandRPart` is 3.856 mm from that tray. This file remains the measured `(0, −12, +4)` seat.

This file merges the proven right-bench release and the wired-battery exit notch into the v119 review, then removes the two new physical interferences. It does not change the screwless shells, the eight drives, the signed ratios, the Hand belt station, the external arms, or the 6802ZZ seats.

Reopened in a fresh FreeCAD 1.1.4 / OCCT 7.8.1 process:

`Ø220-V2-v120-Clash-MERGE.FCStd`

SHA-256 `2f754b8d964a6b675d495c2c9e5f843bf42fc856fa3d00855f6cf2b2c16cf896`

The v119 source is unchanged: `47063c9799e85b85b2b8988d14b1ceeed3332b7fc5e0c67004d102ca5a86898b`. Receipts are in [validation.json](validation.json) and [merge-report.json](merge-report.json).

## What changed

| Solid | Removed mm³ | Added mm³ | Result |
| --- | ---: | ---: | --- |
| MainDrawer | 39.083607 | 0 | One solid. The proven seam relief, X −0.920 to +1.991 mm. |
| HandRSlide | 100.295807 | 0 | Bench slide corridor. |
| HandRSliderPilotClamp | 1.266562 | 0 | Bench pilot clamp. |
| HandRPart015, PitchRPart015 | 0.410482 each | 0 | Collar-screw sockets. |
| RightOutputAnchor1, RightOutputAnchor2 | 0.166897 each | 0 | Faced seating planes. |
| ConnectedTrialFrame | 329.599287 | 0 | Battery exit notch, cutter X [−50, −37.5], Y [−17, −9], Z [−61.4, −53.6]. |
| AxialRightBayFrame | 2719.950260 | 0 | Local notch through the v116 transverse beam. One connected solid. |

The Steck tray, keeper, both keeper screws, both mount screws, and the populated board move together by `(0, −12, +4)` mm. The motor, gears, bearings, and PCB were not cut. The SideR keeper, both M3 screws, and the SideR drive stay where they were.

`InstalledPiece291` and `InstalledPiece292` are byte-identical to v119, including placement.

## Clearance that this slice removed

Neutral common volume is 0 for the SideR keeper trio and for every listed Hand/Steck pair.

- Frame to SideRBottomKeeper: 0.400 mm. To the two M3 screws: 1.370 mm and 0.470 mm.
- Closest Hand case to the Steck package: 2.160 mm (`HandRPart` / `SteckOpenTray`).

No physical pair increased above its v119 common volume. Inherited stock overlaps, nominal fastener-seat engagement, and the HandRPart003/HandRPart006 clearance reference are unchanged in classification.

The beam notch does not enter the Main locator windows. Those windows match v119 exactly (435.827543 mm³ and 324.281609 mm³). Each locator sleeve still has a Ø4.06 bore face of 78.314878 mm². The 0.001 mm thrust slice between radius 2.03 and 3.06 is 16.470 mm², recorded as 16.47 mm² with the same rounding as the bench receipt. The integrated frame has no separate radius-2.03 face; the bore that carries this area is the sleeve, as it already was in v119.

## Service replay

On the open bench, after the v97 Main packet is off and the shells are parked:

- Hand motor, inboard spacer and flange, slide, pilot clamp, and rear keeper withdraw −X 64 mm with both locator bolts and sleeves installed. All 12 solids are clear, and the reverse stroke covers the same set.
- Pitch motor and inboard D spacer withdraw −X 64 mm on the same terms. All 7 solids are clear.
- Both locator bolts and sleeves then come out, and the bare drawer withdraws −X 75 mm. The stroke is clear.

`HandRPart006` and `PitchRPart006` stay in AccessAndClearance. They are not physical motor solids.

Battery flex, 624 witness solids:

- Sampled lead poses stay at least 0.113 mm from the notched frame by axis-aligned separation. The exact installed pack-sleeve gap to that frame is 0.970 mm. The moved Steck package is clear of the same witnesses.
- Shield 2 translates `(0, 0, −42)` mm clear of the installed leads.
- Shield 1 translates `(0, −56, −56)` mm clear of the leads after they are parked at the 20° tilt. The pitch-20 sample, before that park, still meets the tray; that is the pose the service takes up before the tray moves.

The nine weight-shift parts follow the v119 motion law at ±37° and ±90°. Their swept covers do not meet the relocated Steck package. The cut solids are subsets of the v119 solids, so those weight-shift gaps cannot shrink. The inherited `InstalledPiece325` / `ConnectedTrialFrame` overlap of 12.492 mm³ at 45° remains the v119 classification.

## Still open, and one closed-shell gauge

These CAD checks do not pass print fit, XT60 disconnect force, belt preload, fatigue, or powered load.

Moving the Steck headroom gauge with the package puts `SteckAccess` into the closed shells by about 722 mm³ and 1700 mm³. The physical tray, keeper, screws, and board do not intersect either shell. `SteckMountTools` already met the shells in v119 and still does, at about 16.33 mm³ and 9.11 mm³. Closed-shell wire headroom is not claimed to be unchanged. The recorded service path still parks the shells before the shield and wire strokes.

## Inherited lid overlap

`InstalledPiece217` (`GArmLidL`) overlaps `ConnectedTrialFrame` by 16.730813 mm³ in this file and by the same volume in the unchanged v119 shapes. Both placements are identity, and the notch added no material, so the exit cut did not create it. The v119 fit list does not mention this lid. It remains an inherited seated overlap.

## Left Pitch motion

`PitchLInput` only spins the existing shafts. It does not translate them. The radii below are the edge vertices, and the Steck distances are the nearest Steck vertices. The margins are large enough that a full turn stays clear of the relocated package.

- Motor shaft at (Y, Z) = (−62.2, 33) mm. The rotor, 18T input, spacer, collar, and set screw stay within 12.78 mm of that axis. The package is 47.52 mm away.
- Relay shaft at (−42.25, 0.25) mm. The 42T, 83T, shaft, journal, and retainer stay within 29.44 mm. The package is 71.15 mm away.
- Output about the X axis through the origin. The 39T takeoff, journal, clamp screw, axial stop, and the thirteen left cord-root parts stay within 14.27 mm. The package begins at 60.06 mm.

The stationary motor caps are the closest seated left-pitch solids: `PitchLPart` and `PitchLPart002` are 7.75 mm from `SteckOpenTray` by axis-aligned separation, so the true gap is at least that. Those caps have no `PitchLInput` expression. The frame, drawer, and right beam are pure removals, so they cannot move closer to these unmoved parts. The shells are the unchanged v119 payloads.
