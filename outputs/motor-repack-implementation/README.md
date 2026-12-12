# Incomplete implementation — NOT ACCEPTED; DO NOT INSTALL

No integrated eight-motor CAD was completed. There is no accepted layout, installed motor-layout/mount `apply(document)`, canonical-named final CAD, assembly guide for eight installed motors, or passed operating/service validation in this directory. The only FCStd here is a clearly named **local carrier scratch test**. Do not retrieve it into the canonical laptop filename. The accepted compact input and all prior outputs were read-only. No canonical laptop access, GUI launch, external geometry edit, electronics move, subagent or worktree occurred.

## Implemented and tested carrier

`clip_carrier.py:build` constructs a new printable carrier with a bottom seat, back/side/front locating faces and two shaft-face spring hooks. Hooks are near local V=±16 mm, beyond the Ø22 mm boss, to catch the motor's flat end-face/top region instead of treating its chamfer as retention. Local U is the shaft direction; +W is loading/removal. This is actual BREP implementation, not an illustrated layout.

For the actual saved side motor normalized into this carrier:

- Motor/carrier seated intersection: 0 mm³; measured minimum surface gap: **0.300000 mm**. Nominal body clearance 0.3 mm per face.
- Carrier: one valid solid. Released carrier after root-fixed, volume-preserving piecewise-affine bending: one valid solid.
- Two leaves: 1.2 mm thick, 6 mm wide, approximately 42.6 mm active span; 1 mm nominal hook overlap; 2 mm release displacement along +U. Root starts at W=-20.15 mm and remains attached below that plane. The piecewise-affine deflection model is a geometry check, not physical strain/force/fatigue qualification.
- All twelve finite probes (±0.8 mm in U/V/W and ±2° about U/V/W) produce positive interference. The weakest reported +W probe is **3.900000 mm³**. These are finite restraint probes, not a complete coupled-escape/contact Jacobian proof.
- A conservative continuous 100 mm +W sweep of separate stock body/boss/full-shaft/connector bounding prisms has **0 mm³** overlap with the released carrier. The actual saved stock motor is independently contained in those prisms.
- Save/reopen BREP equality and repeated `prototype_document.apply(document)` pass for the empty-document scratch prototype only. That function deliberately refuses a populated assembly and is NOT the requested integrated delta.

Local prototype assembly: orient the carrier with its floor down, clear supports through the open +W mouth, align the body and shaft with their open channels, and lower the motor along -W while the bevels deflect the two hooks. Verify both hooks recover over the flat front top. For removal, deflect both shaft-face leaves +U by 2 mm with a two-point release tool and move the motor +W. The continuous sweep validates only clearance to this carrier. No installed tool corridor, frame roots, output/pulley disconnection order, shell/cap access or prewired insertion is established. The molded connector is included; actual wires, plug tails, bend radius and strain relief are unknown. Floor-down printing and removable hook supports are proposals; no slicing/support-removal validation was performed. No force, torque capacity, print fit or fatigue qualification is claimed.

Changed required hardware if developed further: new printed carrier geometry and its yet-undesigned installed frame roots. No replacement metal drive part, belt, bearing support, hub or tensioner is completed. No physical transmission was disconnected in a delivered assembly to obtain apparent fit.

## Coordinated layout work, limits and failed/incomplete checks

`packing.py` generates **4,224** poses: 24 MainMotor/MainGear rigid ring-position trials at 15° increments, plus 600 ranked translated/rotated poses for each of the seven other physical motors. The non-main grid spans centers -56..56 mm in 14 mm steps on all three axes, with 48 discrete axis/roll orientations. Full hand cores are restored as stock 34×42×42 mm boxes unioned with saved protrusions; no motor material is cut or scaled. Named motors and both pitch motors use actual saved whole solids. This is a bounded discrete search, not a global search or proof of impossibility.

The initial complete 10,388-pair fixed-hardware screening batch was interrupted because available host memory limited it to one worker. **No result from that incomplete batch is accepted.** Its log records the interruption. A caller-side shape wrapper caches bounds/vertices solely to avoid repeated shell-vertex materialization; worker snapshots remain fresh unchanged BREPs through `CAD/tools/parallel_collision.py:check_pairs`.

The independent **119-pair MainMotor/MainGear screening batch completed** with exact BREP workers. Only original `MainMotor__0` cleared fixed hardware among the rigid trials. The odd ring-position trials include shell/gear tooth-phase interference: no corrected phase/rolling engagement is claimed, and those results do not reject a correctly phased repositioned drive. MainGear remains a full physical solid, not an alias. The original known hand/MainGear collision was not re-audited.

`pack_discrete.py` then ran 4,096 randomized coordinated searches with the one independently screened main pose and conservative bounding-box exclusions for the other motors. Its best subset contains **six motors**, with simultaneous translated and rotated moves of WS, Side left, Hand left and both Pitch motors. It is NOT a six-motor alternative product: two motors are missing, no transmissions/mounts are integrated, and it is not acceptable. `broadphase-best.json` records all transforms and the explicit failure status. An earlier diagnostic omitting the main motor found seven; it was superseded, not called an eight-motor layout. No electronics relocation, extra scope request based on a failed upper seat, or whole-packing impossibility claim follows from either search.

All printable frame/cap/lid/case relief and replacement inboard drives were omitted ONLY during the packing screen. Those omissions are open design obligations. Fixed hardware includes shell, separated shields, boards, switches, battery, ballast, retained outputs and protected Cord/compact parts. Shield volume/spacing/headroom and its positive retention features were not changed. The search does not demonstrate operational clearances, transmission support, belt availability, fixed ratios, hub locking, tensioning, insertion, shell drive function or complete moving environment/joint sweeps.

## Concrete pitch-shaft interface issue for parent review

`motor-interface.json` records exact saved cylindrical surfaces on both pitch motors. Right pitch core ends at X58.0. The stationary Ø10 mm boss ends at **X59.0**. The Ø4.4 mm shaft ends at **X59.2**: only **0.20 mm** projects beyond the boss. Left geometry mirrors this exactly. The prior independently measured existing pulley/boss common is 54.701411 mm³ per side; it is not valid shaft engagement.

A pulley positioned clear of the boss has at most 0.20 mm shaft land before axial clearance. This implementation has no justified locking hub or practical stock coupling on that land. No invented longer motor shaft, boss cut, invisible shaft or unsupported bearing is supplied. Required narrow parent review: identify the intended stock pitch motor and actual shaft/boss drawing, then determine whether the CAD shaft is abbreviated and may be corrected to that stock hardware. This issue is unresolved, not a mathematical proof every possible custom coupling is impossible. Packing, carriers, routes and service remain incomplete independently of it.

## Preservation and delivery

Accepted compact input exact SHA256 verified before use and after all runs:
`2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b`.

Only this new output directory was written. Thus accepted external GArm/GArmLink/Cord parts, joint-output frames, bearings, ranges, ratios and shield mounting features remain unchanged in the input. There is no integrated modified assembly whose preservation can be certified. `protected-geometry.json` states this scope explicitly. Combined slider/kinematics, final all-eight pair tests, operating/combined environment sweeps, installed service sweeps and print-access checks are **NOT RUN / NO FINAL ASSEMBLY**, not passes. Parent's guarded install and five-pose GUI proof must not start from this package.

`COMMANDS.txt` records runtime/dependencies and exact runnable commands. `manifest.json` hashes delivered artifacts; `partial-handoff.zip` is an unaccepted engineering handoff, not an installable result.
