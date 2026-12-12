# Print rules

These rules decide when a practical-ball part is print-ready. They apply to
the V8 practical kit first, and to any later V7 or V8 revision printed the
same way. A check that uses a stricter idea of “no support” is not this
standard.

The kit is printed on a Prusa MK4S in PETG, 0.4 mm nozzle, 0.2 mm layers,
with supports turned on. Extra support is acceptable. A part fails when
support is printed where it cannot be taken out, or when the mesh cannot
be printed in its saved orientation.

## What passes

A part passes when all of the following are true.

1. It is sliced in the orientation saved in
   `CAD/revision_practical_v8/print_kit/manifest.json`.
2. Every region that needs support can be broken out and carried out through
   a straight opening before any hardware is installed.
3. After that cleanup, bores, teeth, slides, snap gaps and flexure travel
   are empty.
4. Any opening that exists so support can leave is a finished feature of the
   part, lined up with an existing mouth, slot, split or window.

A large volume of support is not a failure. An open face that needs a film
of support is not a failure. An extrusion start that a normal support
interface would catch is not a failure.

## Machine

| Item | Value |
|---|---|
| Printer | Prusa MK4S, bed 250 × 210 mm |
| Material | PETG |
| Nozzle / layer | 0.4 mm / 0.2 mm |
| Perimeter | about 0.45 mm |
| Supports | on. Print with snug or organic; check with the kit profile |
| Kit profile | `CAD/revision_practical_v8/print_kit/07_settings_and_checks/02_MK4S_PETG_0p2_DIAGNOSTIC.ini`: snug, 35° threshold, 0.2 mm top gap, XY spacing 80 % |
| Cleanup tool | straight pick, 1.3 mm diameter, 60 mm usable length |
| Minimum clear opening | 1.7 mm in the tight direction (tool plus 0.4 mm) |
| Broad space | at least 20 mm clear in both directions across the approach. Fingers and pliers work there |

## Measuring an exit

A support region is a connected body of support extrusions in G-code sliced
from the saved STL with the kit profile. A region, or a piece of it, comes
out when both of these hold:

- Reach: it faces an outside face or a broad space, or a straight
  1.7 mm-diameter cylinder reaches it from a broad space without touching
  the mesh, over at most 60 mm to the far end of the piece.
- Exit: its outline, swept along one straight line, gets into a broad space
  or clear of the part without crossing the mesh. Starting against the faces
  it was printed on is not a crossing.

A region may be split into pieces at any plane the pick reaches. A path that
turns does not count as straight.

## Orientations

Do not rotate a part to avoid support unless the new orientation is written
into the manifest and the part is checked again. The orientations that
matter for the open failures are:

| Part | Saved orientation |
|---|---|
| PendulumFrame | model +X up |
| BatteryCase | front face down, model −Y up |
| GArmPlateR (fixed sun) | back face down, model +Y up |

The other twenty-two meshes keep the orientation and support note already
in the manifest. Where a generator docstring names a different orientation,
the manifest and the saved STL win: the `integral_ws_top_latches` and
`integral_ws_saddle` docstrings still say +Y up / back face down for the
cradle.

## Rule 1 — Support is allowed

Do not add geometry whose only purpose is to avoid support.

A 45° cone, wedge, teardrop, V-bottom or chamfer prints without support only
when its lowest point, in this part’s real print orientation, sits on the
bed or grows sideways out of material printed in an earlier layer. If that
tip starts in mid-air, the slicer supports it anyway. Leave the face flat
and accept the support, or anchor the shape to material below it. Write
“needs support” on that feature. A flare that helps one orientation does
nothing in another: the frame prints X-up, so a flare drawn for a Z-up
print is not self-supporting there.

Slopes that `DESIGN_NOTES.md` asks for stay, such as the flared spool lips.
In the X-up frame they take support.

## Rule 2 — Support has to come out

Support is trapped, and the part fails, when the kit profile deposits it
(under an underside facing the bed, a bridge the part does not carry, or a
start with nothing under it) and no split of it into pieces passes
“Measuring an exit”. Failing either Reach or Exit is enough: a straight
1.7 mm opening that reaches a chamber wider than itself does not pass.

These pass:

- Support on an outside face, a broad underside, or an open annular mouth.
- Support under a lip whose underside is open to the outside or to a
  straight slot at least 1.7 mm clear.
- A straight tunnel at least 1.7 mm clear, open at one end, with pieces
  able to slide out that end.
- A thin film on an open face that can be peeled with fingers or flush
  cutters.
- A column of support beside a snap leaf, when the column is open to the
  outside and is removed before the leaf is asked to move.

These fail:

- A channel, raceway or pocket that turns, then narrows below 1.7 mm.
- A chamber wider than its exit slit. The press-in cable raceway is this
  case when the diamond is wider than the slit and neither end is open at
  the chamber width. The slit has to be at least 1.7 mm, or an end or a
  side window has to be open at the chamber width, in a straight line.
- Support left inside snap travel, a gear cup, a bearing bore or a sliding
  fit, with no straight way out before hardware goes in.
- A blind hole whose support cannot slide out along its axis: a stepped or
  narrowing bore, or one deeper than the pick reaches.

Through-holes may stay round. Support inside one passes when it slides out
along the hole axis.

## Rule 3 — The opening belongs to the part

If a cavity needs an exit, model one straight opening at least 1.7 mm in
the tight direction, from the cavity to an outside face or a broad space. Line it up with a
mouth, slot, split or window the part already has. One opening is enough.
Do not punch a field of holes. Do not leave a closed decorative pocket that
will fill with support.

The opening stays in the mesh. A slicer setting is not an opening.

## Rule 4 — Walls, lips and leaves

- A wall that carries load is at least 1.2 mm thick. A short cosmetic rib
  may be 0.8 mm where it grows out of a thicker wall.
- A snap is a broad tongue with a real root and enough free length to bend.
  It is not a short stiff barb. Support may print in the leaf’s travel.
  That support has to be gone, through a Rule 2 opening, before the leaf
  moves. The fixed-sun leaves, the cap leaves, the cradle roof tongues and
  the XT60 fingers are this case. Do not shorten, thin or narrow a leaf or
  its hook to clear support; open the cavity instead.
- A lip or hook that faces the bed is allowed to be supported. The support
  passes when the underside is open to the outside. It fails when the hook
  closes a box around the support.
- Tested pinion bores, gear teeth, bearing seats and shaft press-fits stay
  as they are. Do not restyle a fit that has already been printed and tried.

## Rule 5 — Bed and islands

- The face on the bed is a flat patch large enough to hold the part. A brim
  is allowed. A knife edge on the bed is not.
- Nothing starts in mid-air unless support can stand under it and that
  support can leave under Rule 2.
- A bridge shorter than 2 mm over an open gap may print without support.
  A longer bridge uses support and still has to satisfy Rule 2.

## Rule 6 — How the part should look

The part should read as one object: a continuous outer surface, broad edges
where a finger touches them, and openings that look deliberate. A fix passes
when all four hold:

- The old and new solids differ only by the opening, plus any material that
  keeps the walls beside it at 1.2 mm. Nothing else on that part changes,
  and no other part changes.
- The opening is straight-walled and continues an existing slot, split,
  window or mouth: it shares that feature’s axis or one of its edge lines.
- There is one opening per cavity: no field of holes, no waffle of ribs, no
  notch in a visible face that lines up with nothing.
- No new 45° shape sits on an outside face unless Rule 1 anchors it.

Hardware interfaces that are already tested stay visually and dimensionally
as they are.

## What the last release treated too strictly

The last practical-V8 release failed three parts. Most of those findings
came from fracture, fragment-order and 60 mm rigid-shaft checks that this
standard drops. Only trapped support still blocks release. Coordinates below
are in the saved STL (bed-oriented, origin at its minimum corner). Slicer
coordinates from the cleanup guide,
`CAD/revision_practical_v8/print_kit/07_settings_and_checks/01_SUPPORT_CLEANUP_PARTIAL.txt`,
are in brackets. They were measured on the saved STLs on 2026-11-07.

- **Fixed sun, `GArmPlateR`: open.** Each outer pad overhangs the 2 mm outer
  slot beside its leaf stem. The slots are x 18.4–20.4 and 32.5–34.5,
  y 23.6–29.2, with the floor at z 0.8 and the gear face at z 6.0. The pad
  underside is at z 11.3 over x 18.8–20.4 and 32.5–34.1
  [one slot: X 117.2–118.6, Y 102.5–107.5, Z 1–9]. Above z 6.0 the support
  under the pad is open on its outer side and both ends, so it passes.
  Inside the slot it can only leave straight up, and the pad covers that
  line. Pass: the support in each slot passes “Measuring an exit”, for
  example by leaving through the back face in line with the slot. Keep the leaf roots (x 20.4–22.4, z 0–0.8), the pads, the D-socket,
  the teeth and the stub.
- **Frame, `PendulumFrame`: check before editing.** The flagged “wall” is a
  support curtain, not a gap in the mesh. It is about 20 × 1.3 × 56 mm, at
  x 96.9–117.3, y 63.8–65.0 [X 143.8–164.1, Y 95.6–96.9]. It stands on the
  tray top (z ≈ 82.5) against the inner face of the frame wall, under the
  shelf at z ≈ 139. The space in front of it (−y) is 42 mm
  clear. Along −x, a line at z 83.5–120 leaves the part without touching it.
  The 1.5 mm figure was the gap between support strips in the unselected
  2.2 mm blocker derivative. Pass: the curtain and the
  27 × 21 × 43 mm tray/lid/channel support block named in the cleanup guide
  each pass “Measuring an exit” under the kit profile. Add one designed
  opening only where a piece fails. The nine unanchored tray starts belong
  to the blocker derivative and are not a failure by themselves.
- **Cradle, `BatteryCase`: check before editing.** Films 11 and 12 are one
  support layer at z 22.8–23.0. They lie in the 0.4 mm-deep external groove
  (z 22.6–23.6) around each round tube
  [film bounds X 80.0–100.7 and 149.3–170.0, Y 85.4–108.9]. The groove is
  open outward along its length, so the films are on an outside face.
  Where the groove runs into the neighbouring wall, it becomes a closed
  0.6 × 1.0 mm channel at x 21.2–23.2 and 66.1–68.0
  [X 101.6–103.6 and 146.5–148.4]. Pass: no support extrusion lies in that
  closed channel. Do not invent a fracture simulation.

Already acceptable under these rules, and not to be reopened unless a
trapped cavity is found: both caps, both coin retainers, both side
extensions, both arm gears, both arm lids, both switch keepers, the gears,
pinions, arms, pole adapters and output spacers. Their manifest notes say
the support is external or that the part needs none.

## Check

For every support region the kit profile deposits, name:

- the outside face, broad space or opening it leaves through
- the Reach and Exit result from “Measuring an exit”
- that the pieces come out before hardware is fitted
- for any new opening, the Rule 6 result

Write the result in `CAD/revision_practical_v8/PRINT_RULES_CHECK.md`, one
row per part: pass, or the cavity that fails. The kit is print-ready only
when every row passes. Geometric access does not certify strength, snap
force, fatigue or that the ball drives.

## Out of scope

These rules do not ask for the smallest support volume, a support-free
print, or a certified breakaway force. They ask for a mesh that slices in
the saved orientation and gives back every piece of support through a
straight opening.
