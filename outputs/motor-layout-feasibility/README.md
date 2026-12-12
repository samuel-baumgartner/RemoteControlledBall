# Hand-motor layout feasibility — HOLD, no installable result

The bounded search did **not** establish a feasible minimum repackage under the current protected assembly. This is measured rejection of the tested layouts, not proof that every possible internal pose is impossible. A conditional upper rear motor seat clears the main drive, shell and other motors, but collides with electronics, has no qualified mount/release envelope, and has a blocked removal corridor. It is **not** a feasible candidate for installation. No accepted CAD, input, canonical, prior package or motor implementation was changed. Scratch BREPs are analysis geometry only; no new FCStd was made.

Input: `../spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd`, SHA256 `2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b` (verified before opening and at packaging). Canonical laptop hash remains the supplied `54c6eec01c210cba824bfaed16b64d21c25bb55a2c025c98b276513f9278cdb7`; laptop was not accessed. Independent audit `../elbow-motor-overlap-audit/{README.md,audit.json}` is definitive: saved whole right hand motor/MainGear 6576.59920677 mm³, actual remaining core material 6417.48382168 mm³. This pair was explicitly excluded from our baseline rerun. No audit rendering was used, including the excluded white cutaway.

## Geometry and bounded alternatives

All proposed motor tests restore the **whole 34 × 42 × 42 mm stock core** at original X26..60,Y−48..−6,Z0..42, union the saved solid to retain the modeled boss/shaft, and move the complete result rigidly. No motor cutting, scaling or cavity copying. The original boss is Ø10 ×1.6, shaft Ø4.4 ×3.8 from X60; the compound hand motor has no measured connector/harness model. Their unknown dimensions prevent a complete prewired service proof. Named main/WS/side motors retain their actual modeled connectors.

`exploration.json`: reasoned up/rear/outboard/upper rear translations plus lower rear poses, all checked against the physical inventory. Bounding-box scores only selected candidates; no bounding-box overlap was called a material collision. `upper.json`: eight additional upper rear seats. The exploration script requests 16 ranked entries plus 4 fixed family entries (one duplicate up pose); the upper script tests 8 entries. These do not constitute global optimization.

| Family / translation from saved pose (mm) | Representative exact material blockers (mm³) |
|---|---|
| Up (0,0,48) | shell 5385.247; shield1 1658.690 |
| Rear (0,71,0) | pitch motor 15386.384; switchA 133.203; shell 244.296 |
| Outboard (41,0,0) | shell 5960.584; GArmGearR 4563.366; pole bearing 193.709; compact clamp 21.866 |
| Upper rear (0,50,27) | shield1 1991.890; stepdown 940.434; shell 562.576; switchA 35.040 |
| Lower rear, body center (38,22,−49), shaft +X | shell 83.026; WS motor 92.179; coins 1881.695; coin retainer 428.965; case 2981.832 |

None is resolved by clip relief alone. No external GArm/GArmLink/Cord output geometry, bearing, ratio, range, MainGear/MainMotor geometry or pose was changed.

## Exact conditional seat and inboard route

Best developed **conditional scope proposal**, not an accepted minimum: translate intact right hand motor by **(−11,+48.5,+24.5) mm**, rotation identity in global saved neutral coordinates. Body center **(32,21.5,45.5)**; stock body X15..49,Y0.5..42.5,Z24.5..66.5; boss X49..50.6, shaft to X52.8. Shaft axis +X at (Y21.5,Z45.5). Translation length 55.439156 mm (see exact JSON). Full 4×4 matrix is in `proposal.json`.

Exact motor surface gaps (mm):

| Neighbor | Gap |
|---|---:|
| ShellRightJ | 1.604898 |
| ShellLeftJ | 21.269247 |
| MainMotor | 1.344980 |
| MainGear | 13.954543 |
| GElbowR.0 | 0.500000 |
| GArmLidR | 13.931660 |
| GCncShield2 | 63.500000 |
| BatteryCase | 21.477165 |
| GCoins | 47.925000 |

The nonzero gaps above apply only to the seated motor and named neighbor. Electronics are overlapping, and mount clearance is separate.

Drive sketch: retain output axis (Y0,Z0), original inboard groove plane **X62.3**, and 1:1 sense/ratio. New motor pulley axis (Y21.5,Z45.5) parallel +X. Equal pitch radius **5.05**, groove bottom **4.55**, flange radius **6.15**. Two external tangents plus wrap, proposed round-belt diameter **1.0 mm**, center distance **50.32395056**, geometric pitch length **132.37798692 mm** before tension. Belt tangent points and conservative full wrap tori are constructed by `proposal.py`. This preserves the existing coaxial output rather than moving external compact outputs.

Actual stock shaft is too short to reach the belt plane. Proposed custom coaxial Ø4 extension X53..64 couples through a Ø7 collar X50.7..54.5 with Ø4.4 motor bore and Ø4 extension bore. Two MR84ZZ-dimension bearings Ø4/8×3 occupy X54.7..57.7 and X58..61. Pulley flange faces X61.1..61.6 and X63..63.5, core X61.6..63.0, bore Ø4; belt plane X62.3. The 0.1 mm bearing/pulley axial gap is nominal only; axial retainers, locking hub, tolerances, motor coupling torque and bearing-load capacity remain undesigned. Both bearing outer races require one rigid split carrier anchored to the frame, not floating bearings or a long unsupported motor shaft. No carrier topology or load proof is claimed.

These are dimensioned scratch route elements, **not verified standard drive parts**. [EZO catalog](https://www.ezo-brg.co.jp/product/result.php?page=4&product_category=1) supports MR84ZZ 4×8×3 dimensions. [Habasit manufacturer brochure](https://www.habasit.com/-/media/Project/Habasit/PublicWebSite/Documents/English/Habasit-America/Literature/4051-Brochure-Habasit-Profiles-Cleats-Guides-and-HySEAL.pdf) lists its smallest round belt as 2 mm with 20 mm minimum pulley diameter. It therefore does **not** validate this 1 mm belt on ~10 mm pitch diameter. No suitable standard belt, traction/torque capacity, weld or pretension has been selected. A toothed GT2 conversion would require a new inboard sleeve/pulley and axial packaging study while retaining the same coaxial output and ratio; it is not automatically compatible with the protected saved groove. Exact angular ratio under slip is unproved for a round belt.

Actual route/support obstacles, including cap/frame, are retained below. Full tori conservatively overbound belt wrap; a failed torus common is a conservative clearance failure, not measured exact operating belt penetration.

| Proposed element | Neighbor | Common mm³ |
|---|---|---:|
| proposed-motor | GBoard_stepdown | 2156.698512 |
| proposed-motor | GCncShield1 | 4217.460000 |
| proposed-motor | GSwitchA | 125.163649 |
| proposed-motor | GSwitchKeeperA | 256.684000 |
| proposed-motor | PendulumFrame | 11286.848158 |
| belt | CapR | 1.888045 |
| belt | PendulumFrame | 59.559293 |
| coupler | PendulumFrame | 29.207636 |
| extension | CapR | 2.707544 |
| extension | PendulumFrame | 40.991562 |
| bearing1 | CapR | 17.369441 |
| bearing1 | PendulumFrame | 27.404244 |
| bearing2 | CapR | 14.884093 |
| bearing2 | PendulumFrame | 32.390849 |
| pulley | CapR | 19.226058 |
| pulley | PendulumFrame | 47.979076 |

## Edit domains, service and assembly

Changed parts required for this *conditional* layout: replace only right GElbow motor/pulley/spans (members 5..8) with intact relocated motor and supported internal transmission; frame motor cradle and two-bearing carrier; local CapR belt/bearing channels; move/repackage shield1 and stepdown board, switchA/keeper and their mounts/wiring. Existing coaxial sleeve/output and all external compact parts remain geometrically protected. No electronics relocation was modeled or found feasible. BatteryCase relief and both lids also require the separate baseline fixes listed below; pitch/switch hardware cannot be resolved by shaving a mount.

`mount-edit-domain.brep` is an **overbroad rejected trial envelope**, X14..53.8,Y−3.5..46.5,Z20.5..70.5, not permission to remove all material in it. It hits protected MainMotor, shell, pitch motor and electronics. Thus there is no approved rectangular mount domain. A real carrier must be shaped around protected hardware, retain shield mounting roots, and provide rigid locating faces for torque with independent positive release clips. At the seat only 0.5 mm separates motor from pitch motor: a 2 mm lower cradle plate cannot fit there. Three other locating sides and split bearing lands need a new constructive bracket design. No working clip, root connectivity, release force or release-tool clearance was established.

Conservative removal envelope: full motor/boss/shaft bounding prism swept **120 mm along +X**, with shell closed initially. It intersects:

| Neighbor | Envelope common mm³ |
|---|---:|
| CapR | 807.886425 |
| GArmGearR | 2756.477188 |
| GBoard_stepdown | 2156.698512 |
| GCncShield1 | 4217.460000 |
| GSwitchA | 125.163649 |
| GSwitchKeeperA | 256.684000 |
| PendulumFrame | 15996.393477 |
| ShellRightJ | 8954.633287 |

A noncircular *conditional* order is: (1) shell open, electronics relocated and their mounts installed first; (2) new frame/carrier roots manufactured and inspected; (3) intact motor translated from open right side before CapR/GArmGearR and outboard train are installed; (4) install coaxial coupling/extension, split bearing caps and pulley, axial retainers; (5) thread a qualified belt by an established output-sleeve assembly step or a qualified in-situ join, tension and lock; (6) latch motor with rigid torque faces, test release from open shell; (7) install CapR, side gear/external compact assembly at unchanged interfaces, then shell. Reverse disassembly requires shell, CapR/side gear and belt/carrier caps before motor. This order is constructive as a dependency list but **not clearance-qualified**: required output belt threading/join is unresolved and moving electronics have no destinations. It must not be called an insertion pass. No shell-on access is plausible from the 1.60 mm seated shell gap; open-shell access still needs a tool envelope and actual clips.

No continuous operating sweep of the proposed complete package is passed. A common rigid rotation preserves internal relative gaps, but does not prove shell/gear-frame motion clearance, belt behavior, full joint sweeps, wire freedom or coupling/service. Existing main/side released sweeps and disconnected WS release continue to FAIL exactly as the prior motor report states.

## Whole eight-motor physical inventory

`full-inventory.json` contains **2027 pair results**: actual saved main, WS, both side motors and both constituent pitch/hand motors versus the shell, both separated shields, boards, frame, switches, battery/case, ballast, shafts, bearings, caps, external compact parts and remaining compound constituent solids. Fresh BREP worker snapshots, no shared document. MainGear/right-hand baseline overlap is inherited, not retested. The curated physical list is the prior `physical-names.json`; source has no GuiDocument and headless ViewObjects cannot establish visibility. Therefore `visible_extras: []` must NOT be interpreted as a new visibility audit. Source construction intermediates are excluded, not claimed absent. Shield clip features remain represented in their saved physical parent geometry where integrated; independent future clip assemblies require added checks.

All positive baseline pair results follow (no exclusions silently converted to clear):

| Motor | Neighbor | Common mm³ | Interpretation |
|---|---|---:|---|
| MainMotor | GArmLidL | 412.868566 | Printable local relief may resolve; topology/service unproved |
| MainMotor | GArmLidR | 391.533805 | Printable local relief may resolve; topology/service unproved |
| GElbowR.0 | BatteryCase | 294.384000 | Printable local relief may resolve; topology/service unproved |
| GElbowR.0 | GSwitchA | 3.763314 | Hardware/interface conflict; not fixed by mount relief |
| GElbowR.0 | GElbowR.1 | 54.701411 | Hardware/interface conflict; not fixed by mount relief |
| GElbowR.5 | GArmLidR | 4131.867847 | Printable local relief may resolve; topology/service unproved |
| GElbowR.5 | GElbowR.4 | 0.666133 | Hardware/interface conflict; not fixed by mount relief |
| GElbowR.5 | GElbowR.6 | 29.841203 | Hardware/interface conflict; not fixed by mount relief |
| GElbowL.0 | BatteryCase | 355.342055 | Printable local relief may resolve; topology/service unproved |
| GElbowL.0 | GSwitchB | 3.763314 | Hardware/interface conflict; not fixed by mount relief |
| GElbowL.0 | GElbowL.1 | 54.701411 | Hardware/interface conflict; not fixed by mount relief |
| GElbowL.5 | GArmLidL | 4089.387823 | Printable local relief may resolve; topology/service unproved |
| GElbowL.5 | GElbowL.4 | 0.666133 | Hardware/interface conflict; not fixed by mount relief |
| GElbowL.5 | GElbowL.6 | 29.841203 | Hardware/interface conflict; not fixed by mount relief |

Add inherited GElbowR.5/MainGear **6576.59920677 mm³** hardware collision. Pitch pulley/boss overlaps (54.701 each) and hand pulley/boss overlaps (29.841 each) are not automatically acceptable shaft engagements: both pulley rings intrude into boss material and need section/interface review. Hand body/pitch output pulley overlaps 0.666 each are also unresolved hardware intersections. Nominal hole/shaft contact alone would not justify positive solid common. Left hand and both pitch motors remain at saved poses in this baseline inventory; relocation of the right hand motor does not cure their conflicts. No blanket eight-motor acceptance is made.

## Next scope decision and reproducibility

The narrowest **identified enabling scope for this conditional upper seat** is electronics/switch relocation plus a shaped frame/carrier and local CapR transmission relief, retaining stock motors, both separated shields/independent clips, fixed MainGear/MainMotor and unchanged external outputs. This is a lower-bound scope request, not a promise it fits. If shield1/stepdown/switchA poses must remain fixed, reject this seat and authorize a broader multi-motor internal packing study rather than install any motor move. A standard belt conversion may separately require changing only the inboard sleeve/pulley attachment at the same output axis/ratio; that is a specific additional interface decision, not authorization to move compact outputs. Both pitch/switch collisions also need a hardware pose/interface decision, not just printable case relief.

Release access, actual stock connectors/wires, electronics destinations, bracket continuity/torque reaction, positive clips, bearing retention, belt selection/tension/traction and operating sweeps all remain required. There is no certified minimum, no complete assembly pass and no installable motor relocation from this study.

Run `./outputs/motor-layout-feasibility/run.sh probe.py`, `explore.py`, `upper.py`, `full_inventory.py`, and `proposal.py` from the project root; package using system `python3 outputs/motor-layout-feasibility/package.py`. Each script writes only this directory. `runtime-note.txt` records exact host/interpreter/dependencies, commands and corrected exploratory attempts. CAD collision library remains the existing `CAD/tools/parallel_collision.py:check_pairs` with fresh BREP process snapshots; errors/timeouts fail closed. All calculations were headless on pop-os; no rendering, GUI reload, subagents or worktrees. Input hash checked again at packaging. Manifest hashes every delivered study artifact. Scratch geometry is illustrative evidence, not a separate user-facing model or accepted candidate.
