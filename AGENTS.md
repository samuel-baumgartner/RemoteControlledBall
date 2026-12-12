# Agent notes: RemoteControlledBall

## Construction design

Use [the construction checklist](CAD/CONSTRUCTION_CHECKLIST.md) for mechanical
design and assembly changes. Review the applicable items before handing back
a design and summarize the checks and any open items in the handoff.

## Parallel CAD validation

Use `CAD/tools/parallel_collision.py:check_pairs` for independent collision batches;
`CAD/_v7_shell.py` uses it for static and swing checks. Each fresh FreeCAD process
reads its own BREP snapshot. Keep document changes, recomputes and saves on the caller
thread; never fork an initialized FreeCAD process or mutate one document concurrently.
Worker count respects available CPU threads and memory; `CAD_COLLISION_WORKERS`
can lower it. Each pair has a 300-second deadline (`CAD_COLLISION_PAIR_TIMEOUT`).
Worker failures/timeouts fail the batch; incomplete checks must never count as clear.
Reports retain input order. Verify with `remote-work cad CAD/tools/test_parallel_collision.py`;
the tests compare serial results and real saved geometry, and check worker cleanup.

## SolidCraft handoffs over SSH

Deliver SolidCraft `.sc` files with their evaluated geometry embedded. Before
transferring a model, finish the rebuild on the machine producing the handoff
under the shared execution policy and save a separate `.cached.sc` copy. Use a
SolidCraft build compatible with the recipient's. For the x13-sized assembly,
set the design-file limit to at least 3 GiB on both ends. In the desktop app this
is **Preferences → General → Largest file to open → Design**. For a headless
save, `solidcraft-cli run --in "$source" --save "$cached" --max-file-size 3GB`
sets the limit for that run. Increase it if the save reports a larger cache.

Verify that the saved archive contains `cache/model.json` and `cache/bodies.bin`,
that the geometry payload matches the manifest checksum, and that SolidCraft
reported a complete cache. Reopen the saved copy on the producing machine and
confirm that it uses the cache and shows the expected assembly. Transfer the
verified copy over SSH and check its file checksum at the destination. Give the
user the cached copy's path. If SolidCraft omits the cache or the check fails,
diagnose and retry on the producing machine. Report any unresolved blocker
before handing off a file that still requires a rebuild.

## 3D printing: no fake "self-supporting" shapes

A 45 deg cone, wedge, teardrop, V-bottom or chamfer only prints without support if its lowest point, in the
part's real print orientation, sits on the bed or grows sideways out of material printed in an earlier layer.
If that tip starts in mid-air, the slicer has to put a support under it anyway. The shape then only adds plastic,
and a tree support would have carried a plain flat face just as well.

- Know the print orientation first. The export scripts (`CAD/_v*_exp.py`) set it per part; most generator
  docstrings say it too (e.g. the pendulum frame prints x-up).
- Before adding such a shape, find its tip in that orientation. Use it only if the tip lands on the bed or on
  existing material (e.g. a gusset growing out of a wall).
- A shape made for one orientation does nothing in another: a 45 deg flare under a lip helps a z-up print, not
  the x-up frame.
- If the tip would float, leave the face flat and accept a support, or anchor the shape to material below it.
  Write "needs a support" in the docstring instead of claiming it prints without one.
- Check it: slice the bed-oriented STL layer by layer and look for regions that touch nothing in the layer
  below (above the bed). Each one needs a support. One that starts as a point or knife edge and then widens is
  a failed trick.

<!-- remote-work:ssot:start -->
## Shared execution policy

Read `/home/cybersaemi/.agents/remote-work/POLICY.md` before choosing where to run work.
It is the sole execution policy for every agent app; follow its current
execution route and do not duplicate this policy here.
<!-- remote-work:ssot:end -->
