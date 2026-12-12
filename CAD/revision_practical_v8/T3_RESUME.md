# Exact V8 validation continuation

The model is frozen. No design, generator, builder or native edits are authorized in this continuation. The current shared policy requires the linked T3 host `pop-os`, environment `5ba7006e-b7f9-4496-aa9e-09376052e9df`. Access currently rejects project registration with `capability_denied`; the parent has requested repair. Do not start new AWS jobs or run these CAD/layer operations on the user's desktop.

## Inputs and workspace

`T3_INPUTS.json` lists exact relative inputs and SHA256 values; `t3_resume_inputs.zip` contains those inputs. Use a new private writable project copy. Verify every input before running. Do not assume the local project path or local T3 project ID exists on the linked host. Preserve all unrelated jobs. Give each gate its own private HOME/cache/temp/output directory. The relative `CAD/` layout must remain intact.

Frozen pins:

- Native `CAD/revision_practical_v8/candidate/Ball_v8.FCStd`: `465e0f24489c8d9e714696ae7bb4581f2fff5c16bced7bb051e892ee2468e123`
- Generator `CAD/generator/ballgen8_practical.py`: `05efb6b106b1e5fab22c8c78a1f8ed2553a7bd1b2bc54a5679cd71139cd72f35`
- Builder `CAD/_v8_practical.py`: `53543ea3e395a6c82a53aa6910c252effbc0041f5a214b5a181105493d20fcc1`
- Current Frame STL after one bounded seam triangle: `e700ebbabd040ad111a676bc2b22a1cfbe0f48d9122b765434c2d5e2fa27de31`.

Inspect installed FreeCAD/Part versions first. Original proofs use FreeCAD 1.1.4 / build45039. `FreeCADCmd` must be available to `CAD/tools/parallel_collision.py` in each worker. If the installed binary is lower-case or Flatpak-only, a per-run private PATH adapter may expose `FreeCADCmd`; never edit the frozen shared checker or create an SSH backend. Add the private copy's `CAD/generator` and `CAD` to the FreeCAD process Python path. Do not save the native document or recompute it for these read-only shape checks. No GUI/rendering is needed; the parent already independently passed fresh proxy restore, motion-panel Apply/Cancel, native colors/camera, geometry preservation and balance.

## Required operations

1. In a fresh FreeCAD console process, with `REMOTE_OUTPUT_DIR` set to a new output folder, execute `CAD/_v8_practical_winders.py` via `runpy.run_path(..., run_name='__main__')`. Retrieve `practical_winders.json` and complete console log. It must have `ready:true`, four completed batches, all expected rows present and no hits/unresolved items. All three full working bodies must have missing volume zero; the three rounded usable bands and six actual 2mm wrap envelopes must clear every relevant physical part and continuous required ±90° WS enclosure. All three open lay-in paths must remain clear and reach their actual wire material. Main spool AND wire/band/lay-in share the exact original −40° roof transform. Do not use a full360° connector annulus as the required-motion gate.
2. In a separate fresh FreeCAD console process, execute `CAD/_v8_practical_motion.py` with its own `REMOTE_OUTPUT_DIR`. Retrieve `practical_motion.json`, `actual_added_frame.brep` and full console log. Require `ready:true`, three complete batches, complete native containment and inherited-proof pins, no hits/unresolved items, preserved rear annular relief. Every phase of the retained main/side drivetrains, all affected fixed material against continuous WS, and relative shell clock must be covered. Neither a timeout nor an incomplete report is a clear result.
3. With a private HOME and output directory, run `python3 CAD/_v8_practical_print.py`. It creates a print-audit venv under that gate's private `REMOTE_OUTPUT_DIR/.print-audit-venv` using `CAD/tools/requirements-print-audit.txt` and audits only the five changed meshes; the other20 use exact SHA-matched prior proofs. Retrieve `changed_topology.json`, `changed_layers.json`, merged `topology.json` and `layers.json` plus logs. Require topology25/25 passed, layer `complete:true`, every part's SHA matching current print manifest, and no section errors. Layer flags are expected and require the next operation; do not claim support-free printing. Copy the completed merged layers/topology into this private copy's `CAD/revision_practical_v8/print_audit/` without modifying other inputs.
4. Only after step3, fresh FreeCAD process: execute `CAD/_v8_practical_support.py`, unique `REMOTE_OUTPUT_DIR`. Retrieve `practical_support_access.json` and console log. Require `ready:true`, an accepted actual1.3mm cleanup route for every floating-island and overhang flag on all five changed meshes, with all unsuccessful approaches preserved and flag counts matching the exact layer report. Verify the complete front annular corridor. If a merged flag's bounding-box center is unsuitable, a source-only proof refinement may target the actual flagged interface; never change nominal CAD to satisfy a probe.

Any positive clear-pair common volume above0.001mm³ must be reported and diagnosed, even when a helper's historic hit threshold is0.01 or0.02. Positive captures are separate. Persist each final report before declaring its gate complete. Full raw rows/counts/hits must be returned; progress output is not acceptance.

## Already completed: do not rerun

- Mechanical `evidence/mechanical/practical_probe.json`:6282 pairs,11 batches,0 hits. The final three transformed working-spool coverage witnesses are hash-linked to the separately completed exact-native winding subset, each missing volume0.
- Service `evidence/service/practical_service.json`:2930 pairs,6 batches,0 hits, original straight top loading and main module entry.
- `evidence/wiring/{layout_loading,loading_continuous_sweep,layout_wiring}.json`: all ready, actual preconnected pack and wire routing. User confirmed wire length sufficient.
- `evidence/frame_delta/frame_delta.json`: bounded signed difference complete, explicit measured bay-tip mask extension, protected journal/Dkey/4.2mm web unchanged. All23 original SourceBase keep-out cutters remain and residuals are zero in `candidate/practical_build.json`.
- `print_audit/topology.json`: lightweight independent exact binary-STL25-part topology passed; heavy standard topology rerun in step3 is complementary.
- `evidence/export/post_export_seam.json`: one3.03e−6mm² tessellation seam triangle, seven exact-CAD samples below7e−6mm, volume change0.0001283mm³; native and24 other meshes unchanged. `_v8_practical_post_export.py` reproduces this after ordinary builder output. Parent has wired its optional hash-pinned post-export hook; do not alter the frozen builder.
- Independent parent evidence is under `evidence/parent/`; all fresh82proxies and actual nominal lean mismatch0.0148611° passed. No optional new screenshots are required.

The packet remains unsealed until the four operations above complete. The parent will retrieve only this run's intended artifacts, then run the strict local package sealer:25 flat STL names, reused2shells, guide/support/manifest byte-identical inside flat ZIP, all source/native/helper/evidence SHA pins. No canonical promotion before `release.json` is actually ready and persisted.
