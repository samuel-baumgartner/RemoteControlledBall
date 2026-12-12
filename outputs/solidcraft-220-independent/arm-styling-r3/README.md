# Ø220 slim arm · R3

R3 cuts a longer waist into both case rails and lowers the upper edge of the terminal crossbar in two clear spans. Both cases use mirrored cuts and the R2 satin petrol and graphite finishes. The shoulder connection, supports, bosses, bores and service interfaces retain their R2 geometry.

- [Open the SolidCraft 0.51.2 cached preview](Ø220-Arm-slim.cached.sc)
- [Compare the R2 and R3 CAD at the same pose and scale](before-after.png)
- [Right case 115 STEP](parts/GArmR.step) · [Left case 140 STEP](parts/GArmL.step)
- [Verification, per-station sections and SHA-256 checksums](verification.json)

## Measured changes

| Section | R2 | R3 at maximum cut | Reduction | Affected span |
|---|---:|---:|---:|---:|
| Outboard waist on each rail, at longitudinal station 108.20 mm | 6.00 mm wide | 3.85 mm | 2.15 mm, 35.8% | 7.68 mm |
| Rail crown, at station 116.90 mm | 12.00 mm tall | 8.65 mm | 3.35 mm, 27.9% | 18.29 mm |
| Terminal crossbar, at transverse station ±17.95 mm | 11.00 mm tall | 8.60 mm | 2.40 mm, 21.8% | 3.35 mm per flank |

The crown and waist run together from the shoulder side of the rails, with a smooth return into the stock around the crossbar and bore pads. At station 116.90 mm the measured positive-flank rail section changes from 77.99 to 65.12 mm². The terminal crossbar retains a continuous lower web. Its inner upper reliefs and counterbore, lower cylindrical connections, and corner ligaments constrain the cut to the two outboard spans. The full-height center was retained.

## Verification and open items

- Each replacement STEP reopened as one valid closed solid. All 309 protected faces per case match the input after STEP round trip within 0.00001 mm. Both native and reopened STEP subtractive containment checks show 0 mm³ outside R2 at that tolerance. The two native removal shapes match across the assembly mirror plane within the Boolean tolerance. Each case loses about 2.8% of its volume.
- The minimum cut-to-opposing or interface face distance is 1.308 mm on both cases. The narrowest measured corner ligament is 1.342 mm. Both checks clear the 1.2 mm local screen. The receipt distinguishes narrow open-air gaps to the R2 exterior blends from through-material distances. This is a local geometry screen.
- The preview retains all 21 bodies, including both cases and both shell halves. All 75 evaluated non-case body states have identical cached geometry bytes. The original motion records, poses, occurrence transforms, parameters, visibility and appearances are equal. SolidCraft 0.51.2 adopted the checked payload from the delivered archive with zero recomputes. The matched oblique views were rendered with the Radeon RX 580. The case drawings use the same orthographic directions and scale.
- R2 linked the case imports to the verified full-ball mechanical candidate. The prior right and left pitch peer checks and five WS withdrawal stations are recorded in the receipt. A subset at each unchanged rigid transform cannot add an overlap. The archived shoulder, bore and service faces independently passed the STEP checks. The full ball remains outside this run.
- This is a CAD prototype. Peak and fatigue loads, stiffness, stress around the transitions, print orientation, layer direction, slicing, island formation and support access/removal remain open. Review the reduced sections in those checks before physical release.

## Reproduce on the linked CAD host

From the project root, use FreeCAD from the R2 environment and SolidCraft CLI 0.51.2 with the 3 GB limit. The scripts use the pinned R2 archive, its STEP exports and its FreeCAD geometry checks.

```sh
r2="$PWD/outputs/solidcraft-220-independent/arm-styling-r2"
scripts="$PWD/outputs/solidcraft-220-independent/arm-styling-r3/scripts"
source_sc="$r2/Ø220-Arm-exterior.cached.sc"
run_dir=$(mktemp -d /tmp/rcball-arm-r3.XXXXXXXX)
cached="$run_dir/Ø220-Arm-slim.cached.sc"
fc_root="$PWD/reports/v9-resume/deps/squashfs-root/usr"
export TMPDIR="$run_dir" RAYON_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1

env -u DISPLAY -u WAYLAND_DISPLAY PREFIX="$fc_root" PYTHONHOME="$fc_root" \
  PYTHONPATH="$fc_root/lib" LD_LIBRARY_PATH="$fc_root/lib" QT_QPA_PLATFORM=offscreen \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  "$fc_root/bin/python" "$scripts/build_parts.py" "$source_sc" "$run_dir/parts"
python "$scripts/overlay.py" "$source_sc" "$run_dir/preview-input.sc" --parts "$run_dir/parts"
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen \
  python "$scripts/studio.py" save "$run_dir/preview-input.sc" "$cached" "$run_dir/save.json"
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen \
  solidcraft-cli bench-open "$cached" --max-file-size 3GB --debug >"$run_dir/bench-open.log" 2>&1

for rev in r2 r3; do
  model="$source_sc"
  if [ "$rev" = r3 ]; then model="$cached"; fi
  env -u WAYLAND_DISPLAY SOLIDCRAFT_GPU=hardware QT_QPA_PLATFORM=xcb xvfb-run -a \
    python "$scripts/studio.py" detail "$model" "$run_dir/detail-$rev.png" \
    "$run_dir/detail-$rev.json" >"$run_dir/render-$rev.log" 2>&1
  env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen \
    python "$scripts/studio.py" profiles "$model" "$run_dir" "$run_dir/profiles-$rev.json"
done
python "$scripts/compare.py" "$run_dir" "$run_dir/before-after.png"
python "$scripts/verify.py" "$source_sc" "$cached" "$run_dir" "$run_dir/verification.json"
```

The [construction checklist](../work/receipts/construction-checklist.json) and the [original](../../../print-rules-v8-20261107T173205Z/output/PRINT_RULES_CHECK.md) and [S3](../../../print-rules-v8-s3-20261107T204025Z/output/PRINT_RULES_CHECK.md) print-rule checks informed the open items. The slicer and support results in those checks apply to their own parts.
