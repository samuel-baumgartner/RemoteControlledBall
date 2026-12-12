Spatial elbow mechanical/kinematic prototype — POWERED ACCEPTANCE NOT MET

Ball_v8_spatial_elbows.FCStd is saved neutral. Source compact-elbow CAD is unchanged.
All work/evidence lives here; no parent UI macro or historical files were edited.

Critical limitation: two new joints are UNPOWERED in this candidate. The retained
internal motor/6802 assemblies and external output drums have NO connection to
the new joints. Invalid planar cord loops and derived planar motor equations were
removed. There are no fake cable ends, rotating static sheaths, or claimed power
transfer. Motion.DriveStatus and validation.json state this acceptance failure.
This CAD is useful for reviewing the physical axis, forks/pins and slider contract;
it is NOT a complete powered solution and must not be promoted as one.

Geometry: retained fitted shoulder collar, a webbed fork with its real removable
6mm root pin along S=(0,0.8682431421,0.4961389384), mirrored axial -S on left.
Pivot right (116,24,-42), left (-116,24,-42). Root hub has 18.8mm boss width
between 20mm inner fork faces (0.6mm nominal clearance/side). Bore6.4/pin6 gives
0.2mm radial clearance. Root pin inserts from -S; removable M3 end screw from +S
retains it. The fork has a 9.6mm counterbore clearing the pin head. Nominal tapping envelope, no modeled thread or torque/fit claim.
The fork cheeks join through 6mm diameter rear webs and an 8mm diameter shoulder
strut. The link uses an 8mm diagonal web and 6mm distal fork webs. Printed pieces
are valid connected single solids. Supports required; no support-free claim.

The 32mm link carries the independent distal hinge along local +X on BOTH sides
(axial-vector mirroring). Original 90mm forearm, distal headed pin and wire keeper
retained. Pin and keeper follow the root; forearm alone follows the distal fold.
The existing arm-gear shoulder motor remains an X rotation.

Persistent parent-slider contract is fully described in kinematics.json:
Motion.ElbowKinematics='spatial-v1'; Joint1/2PivotR/L, Joint1/2AxisR/L;
ElbowPartsR/L, ForearmPartsR/L, TipPointR/L, ElbowMin/Max, ForearmMin/Max.
Shape coordinates are neutral pre-shoulder with no extra local offset.
Placement = shoulder_X * rotateAround(H1,root_axis,q), adding
rotateAround(H2,+X,f) for forearm. Legacy modified arm/link Proxy=None.
No recompute, Part import or collision checking is needed in the parent slider.
No cable preview metadata is required for this unpowered version.

Positive Elbow closes inward. With shoulder0 and fold0:
R tip X115.650 ->22.317602mm at Elbow50; L tip -115.650 ->-22.317602mm.
Gap231.300 ->44.635205mm, a 186.664795mm reduction.
Tip reference is actual flat distal rod endpoint center, not an invented grasp
point. It remains outside the shell. Forearm fold -35..35 acts independently.
Tests and exact scope/failures: validation.json, persistence.json and
slider-check/verification.json. Limits0..50 and -35..35 are geometry sampling
limits for the unpowered assembly, not strength/fit or powered operating ratings.

Analytic shell bound: shell lies inside radius97.5 sphere. Project every point
onto the rotated root-local X basis: n dot p = 116cos(q)+|H_yz|sin(q)+(x-116).
The trigonometric term's minimum on [0,50] is at an endpoint. This gives the
reported conservative continuous sphere clearance bounds, independent of any
shoulder X rotation and distal X folding. Other hardware and internal joint
clearance use a discrete combined 5-degree grid on BOTH sides. Cross-side
separation uses disjoint X halfspaces at those poses. Arbitrary simultaneous
chassis/battery motion, physical fit, loading and continuous own-joint safety
are unproved. Thread/keeper mating pairs are intentionally excluded from Boolean
collision failures; all other moving hardware is included.

Original hardware geometry checked by volume, area, topology counts and bounds.
Both CNC shields, shell transparency80%, original colors/battery housing retained.
FreeCAD persistence tested after saving/reopening nonzero [23,40,-25]deg poses.
Parent's actual Qt slider verifier passes; no geometry/recompute calls in updates.

Renders: overview.png neutral axonometric; inward_pose.png axonometric;
front.png and top.png closing pose. DEMO ONLY: shoulder60, Elbow50, fold0.
Model restored and saved neutral. Isolated Xvfb, Mesa llvmpipe appearance only;
no GPU performance claims. Top view most clearly shows the front (+Y) grasp gap.

Future drive option: fixed/moving sheath junctions on the root axis with coaxial
tangents can preserve connection under root rotation, as proposed by parent.
Actual supported swivels/ferrules, pin/keeper clearance, two full pull-pull paths,
root drum cable attachment/wrap, motor take-up, tension/preload and bend envelopes
still need design and offline checks. No such mechanism is modeled or validated.

Reproduce with existing FreeCAD1.1.4 runtime at reports/v9-resume/deps:
bash outputs/spatial-elbow/run.sh
bash outputs/spatial-elbow/render.sh
Run verify_persistence.py with bundled Python/PYTHONHOME as in run.sh.
Input expected at ../compact-elbow/Ball_v8_compact_elbows.FCStd; input is excluded
from deliverables.zip. Scripts contain all new geometry and use saved input only;
they do not rerun the old compact build or require its deleted extraction folder.
