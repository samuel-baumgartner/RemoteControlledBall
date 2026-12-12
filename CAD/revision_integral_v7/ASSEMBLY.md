# V7: larger integral retention, no loose main key or XT60 gate

Use this native model with its matching **26 bed-oriented STL files**. Reuse the two current V2 shell halves and selected 8 × 22 × 7.5 mm bearings. The stock motor shafts remain 23.5 mm and the existing 32 moving 10 Rp coins remain, 16 per lower bank. No extra fixed balance coins are used. V8 is not part of this revision.

The separate main-pinion thrust key and XT60 lower gate are removed. The main pinion uses the user's physically tested press fit on the stock D shaft; its shaft socket, gear geometry and tooth phase are unchanged. The remaining frame motor catches retain the motor body. CAD does not predict the press fit's holding force.

Two long, exposed side leaves now belong to the large frame's XT60 holder. They are about 26 mm long, 5.6 mm wide and 1.8 mm thick; inward tips support the wide connector shoulder. Spread their free ends outward in X about **1.8 mm each** from their exposed hook ends to insert or remove the connector from below. Their fixed upper roots stay attached. The connector's solder/lead window remains open: about **12.8 mm across X × 5.9 mm across Y**. Lay two 3 mm leads side-by-side across X, with neither plug threaded through a closed wire tunnel. A round 6 mm bundle is not the loading shape for that window.

The main motor stays centered at X=0 with its longer printed keyed hub; its metal shaft is unmodified. The fixed battery moves to X −9.643513 mm to preserve nominal left/right lean after removing the small pieces. The WS pivot stays at X=0.

## Print and prepare

Print the supplied orientations. The frame prints X-up and needs accessible supports beneath transverse motor/board faces, cable-winder lips and the new XT60 leaves. The leaves' exterior and open solder window are accessible before hardware. A 1.3 mm cleanup tool enters from below (−Z), then approaches the −X underside along +X; the hook ends have exposed −Y release access. Remove support from both sides of every leaf and clear its through-open flexure gap while the frame is empty. Do not fill that space with a solid support block. See `SUPPORT_ACCESS_REVIEW.json` for the exact layer findings and tool routes. Exposed overhangs are not claimed support-free.

The main pinion prints outer gear face down, with its D socket through-open. The fixed-sun key prints flat on its broad face. Output extensions print tip-down; both split tips begin on the bed. Remove support before assembling the hardware.

## Assembly

1. Leave shells, external arms and electronics off. Clear all supports, shaft sockets and release gaps. Test the exposed printed leaves on a small material/printer prototype; the geometry checks do not establish fit force or fatigue life.

2. Insert the bare side motors through their top hatches, then fit their side pinions axially onto the stock shafts. Fit the side lids with their integral thrust forks. For later side service, remove the main drive and CNC first; unwind the side cable before lifting its motor.

3. Keep the main module, WS assembly, boards and shells off during the checked preconnected battery-loading path; both side modules may stay fitted. Orient the battery's short lead-exit face upward. Form two broad U leads through the exposed rear channel, initially separated across X near the battery, then separated vertically outside the holder. Park the whole connector outside at Y −65 mm and 22.5 mm below its seated position, supporting it with the pack. Raise pack, connector and U leads together along +Z through the checked 100 mm approach. Release the actual battery sleeve tongue +X 1.2 mm while seating the pack, then let it return. The checked constant-length routes use **120.78 and 123.12 mm**, each at least 8.84 mm centerline bend radius inside 3.2 mm envelopes for 3 mm leads. Actual free lead lengths and exit positions are unknown: about **124 mm plus handling slack** supports this particular route; it is not a universal minimum. Do not hold the plug far away while forcing short leads taut.

4. With the pack seated, keep the loose connector outside −Y and lower it the remaining 7.5 mm to a station 30 mm below the final seat. Move it inward along +Y below the holder, then hold both integral leaf ends outward 1.8 mm and raise the connector along +Z into its original seat. Let both tips return beneath the wide housing shoulder. Arrange the two leads side-by-side across X through the open 12.8 × 5.9 mm upper window; do not force a round 6 mm bundle through its narrow Y dimension. Reposition the loose leads through the exposed rear/upper opening before fitting other modules. The loading U, rigid connector handoff and final seated arch are separate checked envelopes; flexible tension during rerouting is a physical check. No separate gate is fitted.

5. On the bench, press the main pinion onto its stock D shaft, leaving a 3.0 mm axial gap between the motor front face and the rear end of the printed hub (20.5 mm engagement on the unchanged 23.5 mm shaft). Keep the saved quarter-turn motor clock and matching pinion phase. Insert the motor/pinion together along world (0, +0.766, −0.643), holding the two actual frame-wall catches outward about 1.8 mm at their hooks. Both catches must return behind the motor. **No separate flat thrust key is fitted.** Remove CNC before later main-module service, release both wall catches and withdraw the motor and pinion together. Keep the loose wires clear of this angled insertion mouth, then arrange their final arch after the motor seats.

6. Bench-fit the WS pinion in the empty cradle from below, then insert its bare motor axially from the rear (−Y) into the located pinion. Load 16 existing 10 Rp coins in each lower bank and fit the covers. Hold the motor against its front seat while sliding the loaded cradle from +Y onto the fixed stub. Fit the through-D fixed sun from +Y, then fit the broad sun retainer from +Z with each free tip spread 0.3 mm. Its solid head captures the key; the frame provides the installed motor's rear backstop. Fit the switches from +Y and their keepers afterward.

7. Fit ESP from −Y toward +Y with its catch released +X 0.9 mm and a 2 mm lift; lower those 2 mm to seat it. For removal, lift 2 mm and withdraw straight toward −Y. Fit stepdown from −X with its rail released 1.2 mm; fit CNC last with its positive-Y catch released 1.4 mm. Reverse this order for board service.

8. The checked final battery-to-XT arch uses two nominal 3 mm leads represented above the holder by a conservative 6 mm bundle. Its nominal short-face exit is near Y9.45 mm, its arch base is Z3 mm, its centerline bend radius is 12.3046 mm, and its modeled length is about 75.16 mm. Store the extra loading/service slack in the open exterior cable area, clear of all moving parts; the seated route alone does not establish a minimum loading or service length. Check the real wire length and exit positions before closing the shell.

9. Wind other preconnected cables around the integral stadium bobbins before fitting shells. Lower cable around the exposed outer lip and tighten it underneath; no connector goes through a hole. Keep all wiring outside the moving envelopes.

10. Fit the current bearings/adapters, close the unchanged V2 shell joint and fit thrust spacers and external arms last. Pinch each integral output head about 0.75 mm at its free tips, pass the arm over the released head and let both tips return. No screw, nut, glue joint, tapping or shaft machining is required.

## Service and checks

For XT60 service, open the shell, support both connector halves, spread both integral leaf tips, and lower the whole connector about 30 mm until its wide housing clears the leaves. Unplug it while supported outside the holder. Reverse that sequence to reinstall. Keep the lead pair flat across X through the open upper window and make room for its slack; release access is from −Y. There is no loose gate to remove or lose.

For WS service, open the shell, disconnect and unwind its cable, support its motor, spread the broad sun-key tips 0.3 mm and lift the key toward +Z. Remove the fixed sun and supported cradle toward +Y before withdrawing the motor rearward.

Restart FreeCAD after installing the updated generator, open the matching native file and run `CAD/macros/v7_v8_motion.FCMacro`. Saved colors and coupled motion remain enabled. Drive ratios remain 75:15 side, 60:20 main and 51:15 WS, with −90°…+90° swing travel.

The current nominal mass model predicts −53.87338° / +53.87421° maximum lean, a difference of about 0.00083°. Actual printed density, hardware and wire masses change that estimate. Check physical balance at matching WS stops and adjust existing component positions if needed. Printed strength, snap force, press-fit holding force, fatigue, motor torque and powered operation require physical prototype checks.
