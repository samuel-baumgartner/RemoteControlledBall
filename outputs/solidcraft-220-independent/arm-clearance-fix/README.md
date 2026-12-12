# Ø220 arm clearance repair

The right shell has a polar recess, the right forearm has a tapered inboard flat, and the CAD drives are limited using the coupled joint angles. The original shoulder couplings, bearing seats, linkage geometry, and drive ratios are retained. The repaired assembly was checked on `cybersaemi`.

- [Verified cached SolidCraft arm model](Ø220-Arm-clearance-fixed.cached.sc)
- [Right forearm STEP](parts/RightForearm.step) · [Right-shell relief tool](parts/RightPoleCutter.step)
- [Verification summary](verification.json) · [Motion and collision results](motion-verification.json) · [Native cache and control readback](native-verification.json) · [Full-assembly overlay audit](full-integration-audit.json)

## Results

- **Shoulder into shell.** A Ø55 mm pole cutter starts at world X = 94.65 mm. The relieved shell ends at that plane, leaving **0.732 mm axial separation** from the right housing. Both bodies rotate about the X axis, so that axial separation holds throughout their operating rotation. On the nominal Ø220 rolling sphere a 55° tilt puts the contact point at about X = 90.1 mm, inside the retained rolling band. Load and as-built rolling contact remain open.
- **Forearm into shell.** The shaft flat tapers into the Ø8 mm section at both ends. The STEP geometry check found that only the shaft’s cylindrical outer face was changed. The flat retains **5.10 mm** of shaft thickness and **33.82 mm²** of cross section at its deepest point, compared with 50.27 mm² before the change. At the old 50° pitch collision pose, the exact measured shell gap is **0.879 mm**. Endurance and stiffness under load remain open. [Construction measurements](construction.json)
- **Negative elbow pitch.** The requested Side, Pitch and Hand inputs remain editable. Effective inputs use the same gearing and compensate for shoulder coupling with CAD limits of 0–50° pitch, ±35° fold and ±30° shoulder. An isolated command that previously drove either elbow into negative pitch now holds the elbow at 0°. Existing Operating and Service configurations retain their source move chains. These limits apply to the CAD controls. Powered firmware limits remain unverified.
- **Replay.** All **151 sampled poses and 3,322 arm-pair checks** returned no positive-volume overlap, including the previous shell failures, the requested overtravel commands, and additional samples near 50° pitch. The native cached model reopened with **21 bodies and zero recomputes**. Native drive checks reached 50° pitch and ±30° shoulder and returned exactly to the saved pose. Continuous forearm clearance, the rest of the full-ball system, hardware motion and print validation are outside this result.

## Full-checkpoint integration

The exact x13 R5 checkpoint is pinned by SHA-256 `007b2cc4285d3c40ad3285cc1f8765b468482d9c884ff3dc4610a00e063170e4`. The tested overlay changes the two sculpted R4 cases and right forearm STEP, adds one polar cut to the original shell before its movement, and adds the CAD input limits. All original configuration rows and placement records are preserved. The audit compared 595 retained geometry blobs byte for byte. Electronics placements at the archived Operating and Service settings are unchanged.

The 21-body arm model has a complete cache and passed native reopen. The separate full-ball checkpoint cache build was stopped after it exceeded the local build window. [Full-ball cache attempt](full-cache-attempt.json)

`patch_model.py` builds that exact R5 full-assembly input from a local copy of the pinned checkpoint, the published R4 preview and the supplied STEP files. It also creates the reduced arm model when given the pinned R4 preview as its source.

```sh
python3 patch_model.py /path/to/r5.sc /path/to/r4-preview.sc parts /path/to/arm-fixed-full.sc
```

`build_parts.py` regenerates the STEP assets with FreeCAD. `verify_motion.py` replays the exact contact geometry against the patched full-checkpoint moves. `verify_cache.py` checks the saved SolidCraft model, active limits and neutral reset.
