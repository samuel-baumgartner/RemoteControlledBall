# Ø220 arm exterior

Both arm housings have sculpted shoulder wings and broad rails that crown and taper toward the wrist. Satin petrol identifies the housings, graphite tones down the links, and neutral satin nickel and gunmetal pick out the existing pivots and keepers. The cut profile is mirrored between the cases. The wrist-end trial cuts were dropped to preserve the original bore faces.

- [Open the cached SolidCraft 0.51.2 preview](Ø220-Arm-exterior.cached.sc)
- [Compare the prior and revised CAD](before-after.png)
- [Right case STEP](parts/GArmR.step) · [Left case STEP](parts/GArmL.step)
- [Verification and SHA-256 checksums](verification.json)

## Geometry and cache

FreeCAD reopened each STEP as one valid closed solid. Each case retains 296 protected source faces, including the gear-fit, mounting, bore and shoulder-coupler interfaces. The native Boolean kept these faces topologically identical. The STEP round trip matched the protected face geometry in both directions within 0.00001 mm, and the outward Boolean returned no solid volume at that tolerance. The original occurrence transforms, motion features, joint axes, parameters and other imported geometry were verified against the source document.

The closest cut-to-unchanged-face distance is 1.67718 mm on both cases, measured to a spherical face near the end of the rail. The earlier rail trial had a 0.564 mm open-air gap to an exterior step and a separate 0.812 mm bridge through material to a curved face. The revised taper clears the 1.2 mm screen. This distance check covers the edited regions against the unchanged faces. Global wall thickness, strength and printability remain open.

The preview includes both arm assemblies and both shell bodies. It shows one shell half in the archived visibility state. SolidCraft wrote the complete geometry cache, its payload checksum matched the manifest, and reopening adopted all 21 bodies with zero feature recomputes. The two detail pairs were rendered directly from CAD on the Radeon RX 580. The overview uses SolidCraft’s raster renderer to retain the translucent shell. Each before/after pair shares its camera, lighting and scale.

## Reproduce

Run the FreeCAD and SolidCraft steps on the linked CAD host. From the project root, point `out` at this directory and use a new scratch directory for intermediate outputs.

```sh
out=outputs/solidcraft-220-independent/arm-styling-r2
source_sc=outputs/solidcraft-220-independent/arm-styling/Ø220-Arm-styling-preview.cached.sc
run_dir=$(mktemp -d)
fc_root="$PWD/reports/v9-resume/deps/squashfs-root/usr"
env -u DISPLAY -u WAYLAND_DISPLAY PREFIX="$fc_root" PYTHONHOME="$fc_root" \
  PYTHONPATH="$fc_root/lib" LD_LIBRARY_PATH="$fc_root/lib" QT_QPA_PLATFORM=offscreen \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  "$fc_root/bin/python" "$out/build_parts.py" "$source_sc" "$run_dir/parts"
python "$out/overlay.py" "$source_sc" "$run_dir/exterior.sc" --parts "$run_dir/parts"
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen RAYON_NUM_THREADS=1 \
  python "$out/studio.py" save "$run_dir/exterior.sc" \
  "$run_dir/Ø220-Arm-exterior.cached.sc" "$run_dir/save.json"
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen RAYON_NUM_THREADS=1 \
  solidcraft-cli bench-open "$run_dir/Ø220-Arm-exterior.cached.sc" --max-file-size 3GB --debug
```

[The render script](studio.py) accepts `detail`, `left` and `context` in place of `save`. Run each mode on the source and the cached output under `xvfb-run -a`, with `SOLIDCRAFT_GPU=hardware` for the detail views. Use a PNG path followed by a JSON receipt path.

The full mechanical candidate was read for compatibility. Its arm import records and source STEP hashes matched the audited preview input. [The overlay script](overlay.py) can apply the same two replacements to a separate output from that candidate when its verified archive hash is supplied as `--source-sha256`.
