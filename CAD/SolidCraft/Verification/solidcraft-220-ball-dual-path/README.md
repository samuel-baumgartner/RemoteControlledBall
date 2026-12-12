# Ø220 Ball dual-path CAD checkpoint

Open [Ø220-Ball.sc](internal/Ø220-Ball.sc) in SolidCraft 0.51.2 on pop-os. The saved model adds 6.000 mm of installed R8 reserve to converter lead B. The two complete service changes remain open. There is one native assembly with **Operating**, **Service**, and **Service with tilted pack** rows. Each row uses the 33 × 18 mm Mini560 and one Hand belt per side. The eight drive laws, screwless physical shell, 80 mm pack leads, known SideR, loaded right bay, Steck and both Pitch scopes retain their source features. [Feature map](feature-map.json) · [Source map](source-map.json)

## HandL closed belt

The exact spanning disk follows a closed curve fully inside the indexed 92T belt. A 0.040 mm guard in axial and radial directions cuts four regions of the connected frame, with 78.424 mm² total planar section and 6.274 mm³ total guarded material. The resulting frame is one valid solid with empty common against the complete disk. Both exact archived material curves retain linking number +1 in their old grounds, and the complete cut interrupts both. [Complete span](receipts/HandL-complete-span.json) · [Guarded frame occupancy](geometry/HandLCompleteGuardedFrameOccupancy.brep)

The supported journal still intersects the ideally opened frame. The smallest measured archived-leg stop is **0.084858 mm³** for the upper journal at −Y2 mm. The +Y2 mm leg still shares **42.637 mm³** with the frame. These are exact obstructions for the tested rigid placements. Four relocated sheets still intersect the lower journal’s nominal reaction zone. The joined-panel trial shared 2.076 mm³ with the installed belt and 22.133 mm³ with the lower journal at its seat. At +X2 mm it shared 112.020 mm³ with the retained frame. Panel captivity, supported tool access and withdrawal, extraction with the closed belt, and the load and tolerance checks remain open. The revised stock-anchor head still has its +Y30 mm release and 0.040 mm guarded belt clearance. [Journal stops](receipts/HandL-after-complete-cut.json) · [Smallest journal witness](geometry/HandLCompleteCutMinusY2JournalStop.brep) · [Staged trials](receipts/HandL-staged-sheet-trials.json)

## Mini560 connected service

The saved B jacket uses the original two joint positions and tangents, with a new continuous four-arc R8 stow section. The full B lead is 161.832 mm from male to pad, and A is 161.999 mm. The padded native reserve reopens as a single closed solid and matches the exact guard geometry. It stays in the cover certified against both physical shells over full roll and has a 0.024688 mm conservative signed WS separation bound. [Native reserve](receipts/reserve-native.json) · [Exact reserve](receipts/reserve-exact.json)

The lower rigid route remains +Z6, +Y2.2, +Z4 and +Y48 mm, with 1.300 mm structural separation over the side leg and 1.650 mm in the checked H corridor. At the parked translation, retaining all five on-tray jacket sections would require at least 5.360 mm more on A and 8.479 mm more on B, even with the flex starting at each actual male. The joint trial used the actual +X jacket-to-formed-exit tangent and preserved the formed pad leads. The padded lead-to-lead separation bounds were 0.0267 mm at first lift and 0.3634 mm at the park. At first lift the best ranked lead A still intersects the tray by 8.554 mm³. Both leads have positive tray-guide contacts at the park. The parked wire shapes cleared the checked H tool sweeps. These are results for the two tested stations. Two 1.2 mm external support pads contact the tray underside and clear the checked H tools. The receiver still needs lateral restraint, attachment and load qualification. [Two-lead trials](receipts/Mini560-joint-stations.json) · [Park support probes](receipts/Mini560-park-reactions.json)

Continuous forward and reverse service with both soldered leads retained requires qualified guide and receiving geometry. The existing separated G/H sequence remains a conditional CAD fallback. Its plane represents electrical separation and needs real keyed, polarity-preserving, current-rated hardware and strain relief on both halves. [Conditional G](receipts/service-G.json) · [Stage H](receipts/service-H.json)

## Verification and hardware gates

Run on pop-os.

```sh
./run.sh --verify
./run.sh --replay
```

The full archive opens with 563 live bodies. The revised jacket and inspected hardware reopen as closed solids. The three configurations reopen and restore to their original measurements after both mixed signed drive settings and the local anchor controls. The conditional G/H stages were replayed and returned to neutral. The generic 6 mm switches retain the nominal Ø3.34 guide voids and 0.39 mm stroke. The source census still carries 4,012 unresolved moving-envelope crossings and 1,014 unresolved invariant pairs. XT60 electrical release, PCB fit and polarity, print and bearing fits, physical guide and screw retention, preload, deflection, fatigue and loads remain hardware gates. [Proof ledger](proof-ledger.json) · [Native readback](receipts/native-modes.json)
