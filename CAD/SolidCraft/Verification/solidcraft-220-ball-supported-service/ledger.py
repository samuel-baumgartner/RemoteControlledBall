"""Summarize what the supported-service evidence qualifies."""
import json
from pathlib import Path
import sys

OWN=Path(__file__).resolve().parent


def read(folder,name):
    return json.loads((folder/name).read_text())


def build(receipts,target):
    bind=read(receipts,"bindings.json")
    exact=read(receipts,"Mini560-lanes-exact.json")
    intervals=read(receipts,"Mini560-continuous.json")
    park=read(receipts,"Mini560-park-support.json")
    hand=read(receipts,"HandL-packet.json")
    native=read(receipts,"native-modes.json")
    checked=exact["station_results"]
    combined=hand["trials"]
    wire={"padded_diameter_mm":3.7,"minimum_radius_mm":8.,
          "installed_male_to_pad_lengths_mm":{"A":161.999,"B":161.832},
          "fixed_pack_leads_mm":[80.,80.],
          "freed_before_section":3,
          "formed_pad_ends_and_all_tray_guides_preserved":True,
          "exact_checked_stations":len(checked),
          "station_lane_minimum_gap_or_axis_bound_mm":
              min(s["between_variable_lanes"]["min_gap_or_bound_mm"] for s in checked),
          "station_wire_and_peers_clear":all(not x["positive_common"] and not x["untransferred_near"]
                  and not x["between_variable_lanes"]["positive_common"] for x in checked),
          "motion_and_inverse_interval_qualified":intervals["full_motion_certified"],
          "guarded_cells":sum("lower_mm" in c for s in intervals["coverage"] for c in s["intervals"]),
          "unresolved_cells":sum("unresolved" in c for s in intervals["coverage"] for c in s["intervals"]),
          "park_xyz_mm":park["park_pose_mm"],
          "H_tool_travel_qualified":all(not v["unqualified"] for v in park["tool_sweeps"].values()),
          "H_tool_sweeps_checked":len(park["tool_sweeps"]),
          "nominal_receiver_geometry_certified":park.get("nominal_receiver_geometry_certified",False),
          "operating_closed_shell_and_signed_ws_qualification":"Inherited by stock stow parity and unchanged cut lengths and operating archive.",
          "native_sequence":"The accepted conditional separated G/H replay is the saved sequence.",
          "open":["Native connected motion and return", "Real bench/fixture anchoring and load",
                  "Controlled lateral handling, bend fatigue and physical strain relief",
                  "Release, preload and actual Mini560 soldered ends, polarity and current rating"],
          "receipts":["Mini560-lanes.json","Mini560-lanes-exact.json","Mini560-continuous.json",
                      "Mini560-park-support.json","service-G.json","service-H.json"]}
    summaries=[]
    for trial in combined:
        stops=[]
        for state in trial["stations"]:
            significant=sorted(((k,v) for k,v in state["positives"].items() if "file" in v),
                               key=lambda q:q[1]["volume_mm3"], reverse=True)
            if significant:
                name,row=significant[0]
                stops.append({"translation_mm":state["translation_mm"],"pair":name,
                              "volume_mm3":row["volume_mm3"],"file":row["file"]})
        summaries.append({"variant":trial["variant"],"parts":trial["components"],
                          "tested_stations":len(trial["stations"]),"strongest_stops":stops})
    ledger={"archive_sha256":bind["archive_sha256"],"native_file":"internal/Ø220-Ball.sc",
            "inherited_audits":bind["inherited_seals"],"native_configurations":list(native["modes"]),
            "signed_readback_trials_per_configuration":2,
            "native_service_repairs_landed":[],
            "Mini560":wire,
            "HandL":{"open_crossings":hand["guarded_four_crossings"],
                     "source_positive_span":hand["source_positive_span"],
                     "packet_trials":summaries,"normal_running_shapes_and_signed_drives_preserved":True,
                     "proposed_additional_fasteners":0,
                     "qualified_complete_release":hand["qualified_complete_release"],
                     "remaining":["Captured tool and support approach on the bench",
                                  "Four reversible frame crossings and supported bearing/seat removal",
                                  "Frame reaction faces, escape clearance and packet retention",
                                  "Preload, fits and load capacity"],
                     "receipts":["HandL-native-operands.json","HandL-packet.json"]}}
    target.write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+"\n")


if __name__=="__main__":
    build(*(Path(p) for p in sys.argv[1:]))
