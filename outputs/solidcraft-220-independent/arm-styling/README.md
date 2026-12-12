# Ø220 ball arm styling

The left and right arm cases have matching 1.5 mm tapered rail bevels. The outer cheeks of the wrist links have a heel bevel that fades out before the attachment lobes. The two long compact forearms share the Arms teal at RGB 110, 147, 158.

| Part | SolidCraft body | Change |
|---|---|---|
| GArmR and GArmL | InstalledPiece115 and InstalledPiece140 | Two subtractive rail bevels per case |
| GArmLinkR and GArmLinkL | InstalledPiece119 and InstalledPiece145 | Subtractive heel bevel on each exposed wrist cheek |
| Compact_fore_R and Compact_fore_L | InstalledPiece044 and InstalledPiece055 | Arms teal appearance |

## Applying to the mechanically corrected assembly

Run the patch on a separate output path. It checks the four original geometry hashes and refuses a source that changed those solids. The imported parts retain their body identities, source coordinates, assembly occurrences and motion features. The internal lids, the weight-shift plate, and the other parts and configurations carry through from the input file.

```sh
python3 apply.py /path/to/corrected.sc /path/to/corrected-arm-styling.sc
solidcraft-cli run --in /path/to/corrected-arm-styling.sc \
  --save /path/to/corrected-arm-styling.cached.sc --max-file-size 3GB
```

## Geometry evidence

- [FreeCAD checks](geometry-checks.json) record one valid closed solid per STEP, with every original face outside the approved bevels preserved by the Boolean operation. The closest protected face was 1.834 mm from a case cut and 2.276 mm from a link cut. STEP reimport changed volume by at most 0.000012 mm³.
- [Rest hardware checks](peer-checks.json) cover the nearby active imports in the shoulder, arm, elbow and grip groups. The closest sampled hardware was a wrist retainer clip, 1.276 mm from the removed material.
- [SolidCraft checks](solidcraft-checks.json) cover the archived Operating pose, a sampled arm and pitch motion, and the Service configuration. All four replacement bodies remained closed and within the original bounds. The 18 measured neighbors returned identical geometry at each pose. Each edited solid is an original solid minus bevel volume, so under the preserved transforms it occupies a subset of the original moving volume at every pose.
- [Before and after](before-after.png) shows the shell and both arm assemblies, together with the right-arm detail. Each pair uses an identical camera. The base is the x13 integrated styling source. Its separate mechanical-clearance audit still applies.

## SolidCraft preview

[Open the cached preview](Ø220-Arm-styling-preview.cached.sc) in SolidCraft 0.51.2. It contains the two arm assemblies and ball shell for visual review. SolidCraft wrote the complete model cache, the archive payload matched the manifest checksum, and a fresh open adopted the cache with zero recomputed features. [Cache evidence](cache-checks.json)
