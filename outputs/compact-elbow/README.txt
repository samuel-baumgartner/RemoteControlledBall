Compact elbow CAD motion prototype

Open Ball_v8_compact_elbows.FCStd with FreeCAD 1.1.4. Original input is untouched.
Existing shoulders retained at x~98.5mm. Root hinge (y24,z-42), second hinge
32mm farther along the arm. Cheeks OD22mm. Root pin span x97..129=32mm,
versus 58.4mm before. Useful forearm reach remains 90mm, main rod diameter8mm.
No decorative ball end, remote flange ladder or integral pin through a closed fork.
Flat 2.8mm axial rail, 5mm planar width; fork ears have 6mm wide capsule webs.

Motion controls (degrees): arm_angle_r/l = existing shoulder rotation;
elbow_pitch_r/l = root hinge pitch; elbow_fold_r/l = relative distal fold.
Recommended tested grid: pitch0..40, fold-35..35, 5 degree steps both sides.
Shoulder sampled separately -180..180, 5 degree steps at neutral elbows;
all external part axial positions also give conservative shell separation.
Other simultaneous chassis/shell/swing movements were not exhaustively checked.

Transmission: two existing internal coaxial motor shafts feed separate external
root and fold friction drums. Root idler has TWO grooves: incoming cord center
x106 and outgoing cord center x111. Root pitch cord center x117. Three independent
2mm round cords; displayed 2x2 square swept envelopes conservatively include
all runs AND complete wrap arcs. These are friction cords, not toothed belts.
Pulley groove roots radius8mm, lips radius10mm. Fixed-center stretch/preload must
be established during assembly by elastic cord selection; no tension adjustment,
positive traction, torque capability or load capacity is demonstrated here.
An equal-radius OPEN fold loop gives forearm absolute orientation equal to idler
orientation. Thus root_drive = shoulder + root_pitch; fold_drive = shoulder +
root_pitch + relative_fold (available as derived Motion properties). The dual idler has persistent coupled spin. Internal drive
compound circular shaft phases are represented at neutral; these derived commands
state required motor phasing, not a validated motor controller.

Printed structure: upper arm, link, forearm, dual idler, two removable headed
6mm pins =6 plastic parts/side. Two wire retainers, one M3 radial collar screw and3 cords =12 physical parts including one M3 radial collar screw.
Old prototype was4 printed bodies (integral pins)+3 cord loops=7; this redesign
uses more separable service parts, not fewer physical parts. Printed volume drops
57285 to17713mm3 (~69%), excluding drive endpoints consistently. See metrics.json.
Pin bores6.4mm give0.2mm radial nominal clearance. Cross drills1.6mm accept1.2mm
formed-wire retainers outside the fork faces, with eye heads and bent tails. Pins insert axially into assembled open
forks; retainers fitted afterward, removable without forcing integral pins through
closed cheeks. Fit is nominal CAD clearance, not printer compensation.

Printing: upper arm collar x98 face on bed; plate starts0.5mm higher and needs
support, as do the outboard cheek and bridge. Link x104.5 cheek face on bed;
the root pulley, rail, opposite cheek and bridge are elevated and need supports.
Forearm x109 pulley face on bed; neck and offset round rod are elevated and need
support, plus pulley-lip assessment. Idler axial
face down; raised groove lips/upper groove need support assessment. Pins upright
on heads, ream/drill cross holes after printing. No self-support claim: orient and
slice each part, inspect islands and add supports. No slicing, strength, fatigue,
wear, motor torque or prototype load validation performed.

Unrelated source geometry, shields, shell transparency80%, colors preserved.
Source BatteryCase MultiCommon had a manually saved shape that changed when its
Motion dependency recomputed. Candidate freezes that one saved final shape as a
Part::Feature with same name, swing expression and parent membership, so later
Motion edits preserve the saved housing. Original input retains its Boolean tree.

Shoulder fit correction: original round socket collided with saved splined output.
New collar OD22/bore15.3mm fits the unchanged shoulder output OD14.9mm with
0.2mm nominal radial clearance. A small pocket clears the retained raised key;
minimum measured total interface clearance0.1624mm. An M3 radial screw clamps onto that existing output;
its tapped hole is represented by the thread major diameter (no modeled helix).
Drill/tap the hole and use a real screw; clamping torque and slip are unvalidated.
This adds one hardware part per side. Shoulder architecture/output unchanged.

Verification: verify_compact.py and final supplemental checks use provided parallel_collision.check_pairs in
fresh FreeCADCmd subprocesses, fail-hard on null/invalid/split geometry, Boolean
failures and deadlines. Reopened Motion displacement checks; all moving-piece
pairs on both grids, intentional pulley/cord seats and cotter/pin contact only
excluded. Minima and limits are in validation.json. Samples do not prove continuous
clearance. Renders use FreeCAD GUI on isolated Xvfb, Mesa llvmpipe software renderer;
no GPU performance claim. Camera near/far reset after fitAll to avoid clipping.

Run scripts with reports/v9-resume/deps/squashfs-root/usr/bin/python and
PYTHONHOME pointing at that usr directory; FreeCAD lib added within scripts.
FreeCADCmd wrapper must be on PATH. Build, compare, verify, then GUI render macro.
The provided parallel_collision.py copy is included for reproducibility.
