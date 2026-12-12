Spatial elbow tendon-drive IMPLEMENTATION CANDIDATE — NOT ACCEPTED FOR INSTALL

All changes are confined to this directory. Source spatial-elbow and compact-elbow
artifacts are read-only. The input spatial FCStd SHA256 is recorded in kinematics.
This is an unfinished modeled transmission, with explicit cords/liners/ferrules,
axis-coincident swivels, printed support rods, separate grooves and anchor bores.
It is not an accepted compact drive; validation.json is authoritative about actual
intersections and test scope. Do not replace the proven hinge model with this CAD.

The source root S and distal X pivots/axes, original joint bodies, root0..50 and
fold -35..35 limits are preserved, with localized groove/lead/seat relief cuts.
A 0.207mm3 machining chip was discarded from the root link after groove relief.
The retained internal motor solids were split into two rotating output objects;
GElbow retains the other motor hardware. New grooves only machine external drums.
Original motors, 6802 interfaces, shell and CNC shields are retained. Internal
motor mesh contacts are isolated from new external transmission collision checks.

Two distinct antagonistic strands serve each joint, each in its own groove.
Capstan pitch radii: motor8.4, root9.4, distal8.4mm. Cord CAD radius0.28mm;
liner OD2.5/ID1.1mm. Ferrule OD3mm with 2.6mm through sheath socket, printed seat
OD5.6mm/bore3.2mm. These are prototype dimensions, not sourced hardware ratings.
Axial holes at each groove are cord anchoring/clamp LOCATIONS; actual clamping
screw/hardware design and routing termination assembly are not qualified.
Full toroidal contact features are explicitly ENVELOPES, not additional loops.
An anchored strand uses only a changing portion of its envelope, with nominal
90deg neutral arc reserve versus root50deg, distal35deg and input55.95deg.
Root travel requires8.203mm per strand; distal -35..35 requires10.263mm.
Physical preload, anchoring, slack, winding/strand retention and slip are untested.

FOREARM sheath junctions lie at H +/-50S. Both fixed and moving halves share
that exact point and signed S tangent. Rigid rotation about S preserves their
positions, tangents and route lengths. Root conduits remain shoulder-fixed.
The unusually large junction spacing and outboard loom are packaging drawbacks,
not a claim of compactness. envelopes.json gives actual added neutral/swept bounds.
Bend radii are measured CAD circular arcs; neither manufacturer qualification nor
acceptable friction/fatigue follows from those dimensions.

Motor preview scalar equations (absolute output rotation around global X):
right root_drive = arm_angle - (9.4/8.4)*elbow_pitch;
left root_drive = arm_angle + (9.4/8.4)*elbow_pitch;
both fold_drive = arm_angle - elbow_fold.
At +S motor tangency, positive X rotation moves cable -U; at distal +S tangency
it also moves -U, with opposite proximal lead direction; hence the negative
fold sign. At root +U tangency positive S rotation moves cable -X, requiring
negative right motor angle. Left reflection reverses the root motor sign.
There is no root-angle term in fold_drive: the root-axis sheath junction removes
root path-length variation. Motor electrical polarity/gearing calibration and
any physical motion remain untested.

Parent contract: Motion retains spatial-v1 axes/pivots/tips/limits and lists.
New root-rigid features are in ElbowParts; shoulder features have shoulder-only
Placement expressions and ShoulderParts lists. DriveParts lists include the
separate capstan/shaft objects plus contact envelopes. ForearmParts retains the
folding forearm. Shapes are neutral coordinates with identity local placement.
No runtime Part operations or recompute are needed. No generator proxies added.

Rebuild: bash outputs/spatial-elbow-drive/run.sh
Verify: bash outputs/spatial-elbow-drive/verify.sh (fresh fail-hard workers).
QUICK=1 selects neutral-only debugging and is not full sweep acceptance.
Measure: bundled Python with same PYTHONHOME runs measure.py.
Render: bash outputs/spatial-elbow-drive/render.sh, isolated Xvfb with fontconfig
LD_PRELOAD workaround; llvmpipe appearance only, no GPU performance assertion.
Parent slider checker is invoked through slider_check.FCMacro on isolated Xvfb.

Physical tension/preload, friction/slip, cable/liner material and minimum bend
radius selection, ferrule/socket hardware fit, torque, holding load and fatigue
are all untested. NO powered motor bench test has been performed or claimed.

FINAL MEASURED REJECTION EVIDENCE
Added right-side hardware excluding retained motor/shaft solids, neutral XYZ size:
95.506914 x153.309834 x112.769710 mm; X97.9..193.406914 mm.
Fixed additions size95.506914 x89.602692 x73.544514 mm.
Root-rigid additions neutral size67.268152 x153.309834 x104.030649 mm;
5deg-sampled root0..50 swept AABB91.909974 x169.834591 x132.767009 mm.
The bilateral loom extends to +/-193.406914mm (386.813828mm full width).
Final neutral right-side collision batch has15 unresolved interference failures;
see exact pairs/volumes/bounds in validation.json and quick3.log.
Root-axis junction numerical invariance and route/take-up calculations were checked.
Left and right retained INTERNAL motor volumes below |x|103mm match source exactly.
All other original shapes compared by neutral volume/area remain preserved.
The saved file was reopened for measurements. Left internal geometry preservation
was corrected after neutral collision verification; right route geometry unchanged.
No candidate full collision sweep, parent slider GUI check or renders were run:
user explicitly stopped those after the oversized failed candidate was established.
No overview.png or inward_pose.png is supplied for this rejected candidate.
The parent retains the separately installed proven compact kinematic model.

The ZIP includes read-only input FCStd and metadata for self-contained rebuilding.
run.sh rebuilds the rejected geometry; measure.py labels it rejected and records
bounds/internal preservation. verify.sh alone is a geometric diagnostic, not a
compactness acceptance test. Existing validation.json remains a rejection record.
