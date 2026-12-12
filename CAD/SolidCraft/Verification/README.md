# Independent Ø220 SolidCraft delivery verification

Verified on pop-os with SolidCraft CLI 0.51.2. The two delivery manifests, their source pins, the v95, v96 and v97 source manifests and the CLI checksum all verified. Each direct native test started a fresh headless kernel with a disposable copy of the exact sealed file. The kernel ran with the project output tree masked and opened the archive from its embedded geometry. Nothing was saved back to either delivery.

| Sealed file | SHA256 | Native result |
| --- | --- | --- |
| Ø220-Mechanical-Service.sc | `06b1498996841be650c08f1f8adfb087267ea712877b0e5e2fdb2a8e15b4ea49` | 136 admitted bodies matched the frozen source. The model also contains the hidden nominal shell gauge. |
| Ø220-XT60-Service-Trial.sc | `f311ba8a9fbb7e1fe2ce6b68976f75f75e1c0ead6c860e5fbc315d827e04fc2e` | 261 bodies reopened and measured closed, including hidden diagnostics and local crops. All six controls passed geometry and reset checks. Stock service is blocked. |

## Mechanical service

All eight operating controls are editable installed user parameters. Each was changed alone using the native parameter command, then reset. A separate mixed pose exercised all eight at once. World centroids of moving B-reps matched the signed v97 laws, including WS shaft carrier rotation and the signed (3.4×WS) spin. The measured chassis, installed connector and dock hardware, left bearing and Main stator stayed fixed. Every return matched the original measured bounds and centroids. `ShellRoll` exercised Main rotor and pinion geometry through the (3×) relation. Both full stock shells and the stock WS planet/pinion are absent after closed-body transfer rejection. The admitted subset from the 447-leaf v97 assembly leaves the full WS and Pitch mesh open.

| Control | Individual input | Geometric witnesses that moved |
| --- | ---: | --- |
| WS | +37° | IndexedMotorShaft004, WS motor and cradle |
| ShellRoll | −17° | MainRotor, MainPinion |
| SideRInput | +23° | SideRRotor, right shoulder gear and SideR pinion |
| SideLInput | −31° | SideLRotor, left shoulder gear and SideL pinion |
| PitchRInput | +29° | Right Pitch shaft and inverse-phase PitchRPart018 |
| PitchLInput | −33° | Left Pitch shaft and inverse-phase PitchLPart018 |
| HandRInput | +19° | Right Hand core and captive lock |
| HandLInput | −21° | Left Hand core and captive lock |

The sealed bay translated 67 admitted carried bodies through +X16, −Z100 and −Y180 mm and the three inverse moves. All 44 admitted fixed bodies stayed at their indexed geometry. Direct exact cross-pairs for the drawer and right frame against six named fixed bodies cleared at every endpoint. The continuous frozen v97 replay covered 95 staged members and 92 fixed peers on each leg. On the initial +X16 leg the broad drawer box reported 2.5840 and 1.5844 mm³ against the two left clips. The exact drawer toe crop below X=0 measured 3.446488 mm³. Its conservative swept box cleared both clips, whose maximum X is −0.85 mm. The remainder of the drawer is excluded by X. The −Z100 and −Y180 legs cleared directly in the continuous replay. The return uses the same swept sets. The independent four-pilot bridge containment test left zero residual, and the four separate pilot and plate covers cleared. The generic whole-bridge silhouette Boolean refused its axial seam.

The sealed Main front controls withdrew the screws 22 mm, lifted the cap 65 mm, lifted the five-member pinion packet 65 mm, and returned in reverse. Exact endpoint checks cleared for the named peers. The frozen-source cap sweep cleared all other staged peers. Its upper slab covers overlap the five retained pinion members, which the radial containment replay excludes over the entire cap lift. Together these certify the scoped continuous cap lift. The capsule replay independently cleared the subsequent continuous +Z65 mm pinion packet. The whole sealed cap/drawer Boolean refused the deliberately imposed −Z0.005 mm press because resolving its topology would enlarge a vertex tolerance into a neighbouring vertex. In a fresh sealed-file process the exact local clamp wing and seat cleared at rest and shared **0.002300 mm³** under the same press.

### Reproduced contacts and open scope

- **Pitch relay blocked.** At Y−2.0, Z+0.8904 mm, `PitchRPart024` shared **26.337909 mm³** with the retained Main drawer. At Y−2, Z+2 mm the drawer shared **68.721650 mm³** with the retained right Hand carrier. The exact operands cleared at home.
- **Continuous Main keeper −X26 open.** The conservative strap cover shared **10.772036 mm³** with the Pitch rear clip. The attempted projection left **15.970371 mm³** of the keeper outside its asserted cover. These measurements leave the sweep unresolved. A separate +X0.005 mm press of the actual keeper into the seated drawer reproduced **0.264389 mm³** of common volume.
- **Right shoulder partial.** Eleven specified drop or terminal-transfer covers cleared. The preceding right Pitch +X170 mm and right Hand +X165 mm checks remain open. The native projection Booleans refused and the parked right stock shell is missing as a closed operand. The extended replay also left several stub, SideR pinion, CapR screw and CapR rail axial sweeps open when their projected covers failed or intersected retained parts. The eleven cleared drop and transfer legs leave the full right shoulder sequence open. The left bench, WS snap and stripped-core build remain open.
- SolidCraft recorded import repair warnings and geometry defects. The reopened body parity tests passed, and the measured edit endpoints had no timeline errors. The raw native and replay evidence preserves each refusal and operand.

## XT60 service

The published native replay compared equal on 105 cases with zero unchecked pairs, the stock inventory, the reopened model inventory and the saved-control readback. The sealed-file tests independently exercised each of the six controls in isolation, its reset, and the staged operation and reverse. Both bridge screws, all three Shield 2 solids, the keeper, the female with its boots, and the case and saddle with their modeled terminal bodies moved as expected. The dock, pilots, male, stationary route pieces and reference WS bodies stayed fixed. The staged lower Shield 2 assembly cleared the archived floor datum by 11.85 mm in the published replay.

| Exact sealed test | Result |
| --- | --- |
| Released keeper, mated pair translated 0.25 mm along the pull axis | Pair stays seated and clears the fixed dock and pilots. Moving the male alone gives **30.387500 mm³** common with the female. A positive axial reaction remains unresolved. |
| Stock mated battery group lowered 0.20 mm | The male intersects the fixed cradle by **0.542500 mm³**. |
| Conditional rigid unplug with male held | Exactly **12.00 mm** housing gap. With Shield 2 lowered and the keeper parked, the conditional 65 mm drop cleared the selected exact endpoint operands. The published replay covered the selected continuous rigid and terminal-envelope paths. |
| B-port window | Required R8 cores at 3.5 and 9 mm share **0.032704** and **0.033027 mm³** with the previous diagnostic window. The same cores and both full-depth terminal covers clear the delivered dock. |
| Exact closed-shell crop at installed position | Clearance **0.003838195 mm**. A 0.020 mm artificial dock shift toward the measured nearest point produced **0.0000201127 mm³** common. The print and placement tolerance budget remains open. |

The conditional male-held result depends on restraint independent of the modeled stock keeper. End-to-end stock unplug, battery removal and reassembly remain blocked. The moving paired harness between its real strain reliefs remains open. The archived lengths, boot envelopes and initial R8 turns cover the specified terminals. The continuous modeled WS motor and cradle result between sampled poses carries the pinned route certificate. The stock WS planet failed closed transfer and was excluded from the relevant rigid route by its conservative outer cylinder.

## v97 dock and window exclusion

The pinned v96 and v97 archives have identical stored B-reps and matching local poses for the stock dock, male, two pilots, left shell and right bay frame. The loaded bay includes changed Main drawer and keeper shapes, and v97 adds the upper cap. The v96 clearance number therefore was checked against v97 geometry.

The frozen 95-member v97 bay and the exact delivered mechanical subset both have minimum world X **−0.92 mm**, at the Main drawer, before the positive-X stroke. Using the measured bounds of the delivered XT60 solids and 0.01 mm of padding on each side, the complete forward and reverse bay path has at least **37.8133 mm** X separation from the exact delivered dock and **36.5100 mm** from the more restrictive B-window terminal cover. The smallest guarded distance across the named connector, hardware, boots and stationary branches is **30.2100 mm**. This proves the rigid X exclusion for the named window/dock geometry at the staged bay datum. Combined v97 integration remains **unknown** across the service motions, full shell, stock missing peers and paired harness.

## Physical-only checks

Printed fits and tolerance stacks, connector unmate force and available axial contact land, actual boot diameters and runoffs, usable cable length, bend and strain relief, clamp and screw preload, creep, tool access with real hardware, and fixture and stand strength require physical evidence. This audit used CAD only.

## Commands and evidence

Run from the project root on pop-os. Keep the native modes sequential when the host is short of memory. The first concurrently started audit had a process exit 137 and two clearance-admission refusals. The sequential runs completed those tests and the initial error logs are retained. An extended source replay later lost its kernel to signal 9 during the additional right shoulder gear +X14 mm projection. The bounded rerun covers the requested Main sweep and the right Pitch and Hand axial checks. The separate eleven-leg shoulder drop replay completed. The original experiment sources were never modified.

```bash
out=outputs/solidcraft-220-delivery-verification
"$out/verify_inputs.sh"
"$out/run_replays.sh" xt60
"$out/run_replays.sh" mechanical
for mode in mechanical-controls mechanical-service mechanical-cap-local xt60-controls xt60-contacts; do
    python3 "$out/verify_delivery.py" "$mode"
done
"$out/run_replays.sh" mechanical-extra
python3 "$out/check_dock_exclusion.py"
python3 "$out/summarize.py"
(cd "$out" && sha256sum --strict -c SHA256SUMS)
```

[Machine-readable acceptance](acceptance.json) · [Mechanical controls](mechanical-controls.json) · [Mechanical service](mechanical-service.json) · [Exact cap clamp wing](mechanical-cap-local.json) · [XT60 controls](xt60-controls.json) · [XT60 exact contacts](xt60-contacts.json) · [XT60 replay](xt60-fresh-replay.json) · [Dock and window exclusion](dock-exclusion.json) · [Input verification](sealed-inputs-final.log) · [Checksums](SHA256SUMS)
