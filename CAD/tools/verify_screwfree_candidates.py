"""Check the exact three release candidates in the shared runner's private workspace.

Run with remote-work exec python3 CAD/tools/verify_screwfree_candidates.py.
Copies candidates only inside that job; never run against the desktop checkout.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil

ROOT = Path(__file__).resolve().parents[1]
if not os.environ.get("REMOTE_OUTPUT_DIR"):
    raise RuntimeError("Use the shared remote-work runner's private workspace")
OUT = Path(os.environ["REMOTE_OUTPUT_DIR"])
EXPECTED = {
    7: ("validation_v7_screwfree/parent_candidate_v5/Ball_v7.FCStd",
        "8a5d56eb5d3840f063b9a0bd367bc223c593f4b579c45d13396b8011afd66a48",
        "ballgen7_screwfree", "36c7447e82ded57d1b687a2443c3efcb2f52b35b30a93049d877ab3a56b5a40b"),
    8: ("screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd",
        "b3f0fba3e83726d51b83086822b3744c9eb7bf320f942fff9606d1c9b60939c7",
        "ballgen8_screwfree", "b9ae1599ee096a8d11cabf921bbdf21ebb5de74d182483f538ed388782e5a453"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for version, (source, model_hash, module, source_hash) in EXPECTED.items():
    if sha(ROOT / source) != model_hash or sha(ROOT / "generator" / (module + ".py")) != source_hash:
        raise RuntimeError("Candidate or generator changed: V" + str(version))
    shutil.copy2(ROOT / source, ROOT / f"Ball_v{version}.FCStd")
os.environ.pop("CAD_EXPECT_GENERATOR_MODULE", None)
os.environ.update(CAD_VERIFY_VERSIONS="7,8", CAD_REQUIRE_SCREWFREE_PROXY="1")
runpy.run_path(str(ROOT / "tools/verify_final_assemblies.py"), run_name="__main__")

motion = json.loads((OUT / "motion_panel_report.json").read_text())
startup = json.loads((OUT / "addon_startup_report.json").read_text())
assert {row["version"] for row in motion} == set(EXPECTED)
assert {row["version"] for row in startup["models"]} == set(EXPECTED)
for row in motion:
    _, model_hash, module, source_hash = EXPECTED[row["version"]]
    assert (row["model_sha256"], row["generator_module"], row["generator_sha256"]) == (
        model_hash, module, source_hash)
    assert row["colors_preserved"] and row["motion_panel_visible"]
for row in startup["models"]:
    assert row["proxy_module"] == EXPECTED[row["version"]][2]
(OUT / "parent_integrity.json").write_text(json.dumps({
    "ready": True, "expected": EXPECTED, "startup": startup["models"],
    "scope": "Pinned native files and sources; normal startup, actual visible motion panel, coupled Apply/Cancel, colors and camera."
}, indent=2) + "\n")
