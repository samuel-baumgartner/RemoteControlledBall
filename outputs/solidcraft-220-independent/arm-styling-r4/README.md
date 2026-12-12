# Ø220 arm case · R4

Both replacement cases use a continuous rolled rail surface from the shoulder side into the terminal land. A single spline sets the crown height and outer cheek together. It distributes the taper along the rail and leaves the shoulder seat, hardware pads and service reliefs in their original locations. R4 starts from the R2 cases and restores the straight R2 terminal crossbar. The R3 notches are gone.

- [SolidCraft 0.51.2 cached model](Ø220-Arm-clean.cached.sc)
- [R3 and R4 shown at the same pose, scale and finish](before-after.png)
- [Right case 115 STEP](parts/GArmR.step) and [left case 140 STEP](parts/GArmL.step)
- [Geometry, archive and render verification](verification.json)

## What changed from R3

The shoulder-end taper replaces the short, deep R3 waist. The rolled cheek continues past the end of the R3 crown cut and tapers back into the stock rail before the terminal. The full-height crossbar covers a blind bore ending 1.10 mm behind its exterior face. The inner reliefs and lower connections also run into that web. R4 retains the R2 crossbar and its existing bore cover. The 1.20 mm local screen applies to the new rail cuts.

Each rail cut runs from station 103.97 to 131.88 mm. That is 27.92 mm of continuous taper, compared with the 18.29 mm R3 crown cut and 7.68 mm R3 waist. R4 restores about 44 mm³ per case in the two terminal notches and restores some of the R3 pinch near the shoulder. Each case gains about 21 mm³ overall compared with R3 and remains about 489 mm³ below R2.

The table uses the positive flank of case 115. Rail width is a chord 4 mm behind the nominal R2 crown, and height is measured on the nominal rail centerline. Section areas use the same window around the R2 rail in all revisions.

| Location and measurement | R3 | R4 |
|---|---:|---:|
| 108.20 mm · rail width at the old waist | 3.85 mm | 4.73 mm |
| 111.00 mm · rail width | 5.73 mm | 3.83 mm |
| 120.00 mm · rail height | 10.57 mm | 9.37 mm |
| 121.00 mm · rail section area | 67.18 mm² | 58.77 mm² |
| 126.00 mm · rail height | 12.00 mm | 11.43 mm |
| ±17.95 mm across the terminal · crossbar height | 8.60 mm | 11.00 mm |

## Verification and production work

Both STEP files reopened as single, closed solids, with 307 untouched faces per case matched to R2 at 0.00001 mm. The native and reopened parts have zero outward volume relative to R2. The mirrored native cuts also have zero Boolean volume difference. Each case clears the 1.20 mm local screen with a 1.270 mm minimum separation to checked opposing and interface faces. The minimum continuous bridge across the 18 measured rail chords per case is 3.826 mm.

The archive diff checks both source revisions. The arm assembly keeps the original shoulder coupling, bores, hardware parts, poses, motion definitions and material appearances. The two replacement parts occupy a subset of R2 at the same rigid transforms. That carries forward the prior pitch and WS withdrawal checks against R2. The full-ball motion sweep was outside this case-only check.

SolidCraft 0.51.2 reopened the delivered archive with 21 bodies and 57 cached feature states. It adopted the cache with zero recomputes. Both cache members are present and the geometry payload SHA-256 matches the manifest. All 75 evaluated non-case body states are byte-identical to R2 and R3.

This is a CAD prototype. Peak and fatigue loads, stiffness, stress, print orientation, and layer direction still require validation. Production also needs slicing, island checks, and support reach and removal. The [construction checklist](../work/receipts/construction-checklist.json) and [print-rule checks](../../../print-rules-v8-s3-20261107T204025Z/output/PRINT_RULES_CHECK.md) cover the criteria and prior results for their tested parts.

## Reproduce on pop-os

From the project root, run the script with a new output directory. It uses the pinned R2 and R3 archives and STEP files, the pinned FreeCAD runtime from `reports/v9-resume/deps/squashfs-root/usr`, SolidCraft CLI 0.51.2, Pillow and Xvfb. It uses the R3 overlay, native save retry, GPU camera, orthographic projection and cache checks. The preview uses the original satin appearance. The GPU preflight and selected discrete adapter are checked for both renders.

```bash
outputs/solidcraft-220-independent/arm-styling-r4/scripts/run.sh /path/to/new-output
```

For a headless open of the delivered model, use the same file limit used to save it.

```bash
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen RAYON_NUM_THREADS=1 \
  solidcraft-cli bench-open \
  'outputs/solidcraft-220-independent/arm-styling-r4/Ø220-Arm-clean.cached.sc' \
  --max-file-size 3GB --debug
```
