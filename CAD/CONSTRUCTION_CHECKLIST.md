# General construction checklist

Use this for new or revised mechanical parts and assemblies. Verify the
electronics before planning the layout and repeat the check before handoff.

- [ ] **Verify the electronics before editing.** Identify the approved
  electronics reference for the assembly revision. Compare every electronics
  part in the starting assembly against it, including part identity, revision
  and quantity, dimensions, placement, orientation, mounting, connectors, and
  wiring where specified. Record any missing, extra, mismatched, or unverified
  items and the reference used.
- [ ] **Keep it simple.** Use the simplest geometry and fewest parts that meet
  the requirements. Reuse standard parts and proven interfaces where they fit.
- [ ] **Start symmetric.** Mirror the layout where both sides do the same job.
  Break symmetry for a specific need, such as tool access, wiring, balance, or
  preventing reversed assembly. Note why.
- [ ] **Give every part a home.** Check that each printed part and piece of
  hardware is supported, positioned, and retained in the assembled product.
  Moving parts should be guided through their intended motion and retained
  against unintended movement. Check that any captive hardware stays captive
  during normal use and service.
- [ ] **Size parts for the loads.** Set a minimum printable thickness for the
  material, process, and orientation. Estimate the largest plausible forces
  and where they travel, including assembly, normal use, and likely peaks.
  Check bending at long levers, thin sections, clip roots, and fastener bosses.
  Compare the estimated loads with what the chosen section can carry, then
  increase thickness or change the geometry where more margin is needed.
  Account for print layer direction and repeated loads where relevant. Use
  the applicable [print rules](PRINT_RULES.md#rule-4--walls-lips-and-leaves) for
  kit minimums.
- [ ] **Choose accessible retention.** Use clip-ins by default for simple
  retention. Use screws for stronger clamping when there is room to insert and
  drive them in assembly order, including access to any nut or insert. If a
  joint needs to hold firmly and a screw cannot fit or be reached, design a
  clip for the expected load. Check engagement, how the clip flexes, and how
  it releases if service is required.
- [ ] **Write the assembly and service order.** Step through how parts go in,
  get fastened, and come back out where service is needed. Check hands, tools,
  plugs, and wires at each step. Confirm the last part can actually be fitted
  with the earlier parts installed.
- [ ] **Check fit.** Allow for real hardware dimensions, print tolerances,
  and the intended slip or press fit. Include tool and cable clearance where
  they affect fit.
- [ ] **Verify the entire motion path.** Check the continuous volume swept by
  each moving part and everything it carries. Cover operating travel, coupled
  motions, and every leg of installation and removal against the parts present
  at that stage. Verify required clearance and identify intended contacts.
  Check moving wires for pinching, strain, and bend room. If only discrete
  positions were checked, report the sampled range and leave continuous
  clearance open unless a conservative bound also clears the gaps.
- [ ] **Check the actual print orientation.** Inspect the sliced layers for
  floating islands. Each new region must start on the bed, grow from an
  earlier layer, bridge a printable span, or have removable support. Verify
  that tools can reach the supports and that the supports can come out before
  hardware goes in. See the [print rules](PRINT_RULES.md) for the kit.
- [ ] **Keep colors consistent.** Give parts that move together a shared color
  in CAD. In groups with both printed parts and electronics, use the same hue
  with a slightly lighter shade for the printed parts. Keep that brightness
  difference consistent across assembly views.

## Ø220 ball checks

- [ ] **Roll the complete shell.** Check both closed shell halves through 360°,
  including the seam, ring gear, and bearing seats. Cover the allowed coupled
  weight-shift and arm motion, including carried hardware and wiring. Record
  the tightest clearance and compare it with the tolerance allowance.
- [ ] **Check loaded balance.** Include the shell, battery, electronics, wiring,
  fasteners, and printed parts. Calculate neutral balance, left and right
  maximum lean, and whether the target lean is reachable within the allowed
  travel. Use measured masses where available and record estimates.
- [ ] **Check the drivetrain.** Verify pinion and ring-gear mesh and backlash
  through a full turn. Estimate the loads on the motor, pinion, shaft, and
  bearings during startup, reversal, and peak demand.
- [ ] **Check the homing geometry and limits.** Verify that the weight-shift
  switches trigger before hard contact, can release, and leave room for
  the firmware's soft limits. Use the firmware and wiring reference for
  the build being checked.
- [ ] **Check the battery service path.** Verify the full sequence for opening
  the shell, unplugging the XT60 by its housings, removing and reinstalling
  the battery, and closing the shell. Include the connector boots, usable
  cable lengths, strain reliefs, and pinch clearance.
- [ ] **Reopen the deliverable.** Open the exact saved CAD file being handed
  back. Verify both shell halves, required bodies, and motion controls are
  present. Exercise the controls and confirm they return to the saved pose.

## Use Python for repeatable work

Prefer existing Python generators and scripts for CAD changes, load estimates,
measurements, collision and swept-path checks, exports, and print checks.
Reuse the tools in [CAD/tools](tools), including
[parallel collision checks](tools/parallel_collision.py) for independent pairs
and [print-island checks](tools/check_print_islands.py) for bed-oriented STLs.
Extend an existing script when a needed check is missing and can be automated.
Keep inputs and detailed results in files. Print a short pass/fail summary
with the relevant part or path segment, and read detailed output when it is
needed to diagnose a failure or understand coverage.

## Before returning the design

- [ ] **Verify the electronics again.** Repeat the complete comparison on the
  saved final assembly against the same reference or an explicitly approved
  revision. Use the same script for both inventories where practical. Record
  approved changes and report any remaining discrepancies or gaps as open.

Run all applicable checks that can be done digitally, including the CAD or
slicing portion of checks that also need a physical test. Mark each result
as passed, failed, open, or not applicable. For an open digital check, report
what was verified and what specifically prevents the remaining verification.
Include the key load estimates and resulting thicknesses, the assembly order,
and links to the evidence.

List only checks that require access to the physical ball under **For the
user to check**. For each, give the action and expected result. Examples
include printed fit, clip retention and release, connector handling, powered
homing and STOP response, and a slow roll under load.
