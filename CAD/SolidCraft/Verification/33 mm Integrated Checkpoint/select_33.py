"""Remove the 29 mm product variant while preserving original 33 mm operands."""
from pathlib import Path
import sys

from configure import Session
from integrate import BOARD_LENGTH, MINI, archive, digest, doc, index, read, write
from replay import projection

SPARE_IDS={42008,42010,42011}
REGISTRATION=42009
OLD_MODES=("Operating 29 mm","Service 29 mm","Service with tilted pack 29 mm")
SPARE="Mini560 29 mm captive spacer"


def select(source,dest,map_path,receipt):
    before=doc(source)
    source_map=read(map_path)
    delta=read(MINI/"source-id-patch-map.json")["33"]
    trimmed=doc(source)
    features=index(trimmed,"features")
    scope=projection(source,"select-33-mm-native-configuration",
         ["StepdownStock","Mini560 provisional component envelope",SPARE,
          "HandLPart010","HandRPart010","HandLPart010 circulating","HandRPart010 circulating"],
         keep_table=True)
    events=[]
    with Session("native-retire-29-mm-configuration",source=scope) as sc:
        for mode in OLD_MODES:
            events.append(sc.execute("config.row",name=mode,delete=True))
        for i in sorted(SPARE_IDS):
            events.append(sc.execute("config.column",feature=features[i]["name"],delete=True))
        events.append(sc.execute("config.column",param=BOARD_LENGTH,delete=True))
        native_table=sc.execute("config.table")
        assert native_table["active"]=="Operating"
        # The projection retains only columns used by its selected bodies.
        # These stable table edits are applied to the unprojected archive below.
    tab=trimmed["configs"]
    keep=[i for i,c in enumerate(tab["columns"]) if c.get("suppress") not in SPARE_IDS
          and c.get("param")!=BOARD_LENGTH]
    tab["columns"]=[tab["columns"][i] for i in keep]
    tab["rows"]=[{**r,"cells":[r["cells"][i] for i in keep]} for r in tab["rows"] if r["name"] not in OLD_MODES]
    tab["row_identities"]={str(r["id"]):tab["row_identities"][str(r["id"])] for r in tab["rows"]}
    assert all(r.get("suppressed") for i,r in features.items() if i in SPARE_IDS)
    assert features[REGISTRATION]["translate"]==[BOARD_LENGTH+" - 33 mm","0","0"]
    paired={1446:delta["replace_features_at_original_station"][0],
            31801:next(r for r in delta["append_features_in_order"] if r["id"]==31801)}
    for i,r in paired.items():
        assert {**features[i],"length":"33"}==r
    trimmed["features"]=[paired.get(r["id"],r) for r in trimmed["features"]
                         if r["id"] not in SPARE_IDS | {REGISTRATION}]
    selected=int(index(trimmed,"params","name")[BOARD_LENGTH]["expr"].split(" ")[0])
    assert selected==33
    trimmed["params"]=[r for r in trimmed["params"] if r["name"]!=BOARD_LENGTH]
    trimmed["favorites"]=[r for r in trimmed["favorites"] if r!=BOARD_LENGTH]
    trimmed["appearances"]["bodies"].pop(SPARE)
    trimmed["visibility"]["hidden_bodies"]=[n for n in trimmed["visibility"]["hidden_bodies"] if n!=SPARE]
    trimmed["metadata"]["com.rcball.integration"]["mini560"]="Selected 33 × 18 mm nominal from photograph-derived drawing. Physical PCB and polarity unmeasured."
    archive(dest,trimmed,[source])
    after=doc(dest)
    changed={i for i,f in index(after,"features").items() if f!=features[i]}
    assert changed==set(paired)
    assert before["components"]==after["components"] and before["occurrences"]==after["occurrences"]
    assert not any("29 mm" in r["name"] for r in after["configs"]["rows"])
    assert all("29 mm" not in r["name"] for r in after["features"])
    source_map["mini560"].pop("29_mm_spacer",None)
    source_map["mini560"].pop("new_output_window_placement",None)
    source_map["mini560"]["selected_nominal_pcb_mm"]=[33,18]
    source_map["selected_candidate_sha256"]=digest(dest)
    source_map["eliminated_29_mm_features"]=sorted(SPARE_IDS | {REGISTRATION})
    del source_map["suppress_in_33_mm"]
    source_map["service_parameter_names"]=[n for n in source_map["service_parameter_names"] if n!=BOARD_LENGTH]
    write(map_path,source_map)
    write(receipt,{"archive_sha256":digest(dest),"source_configured_33_mm_bytes_sha256":digest(source),
          "equivalence":"The common 33 mm rows prior to and after selection contain exactly the same geometry and placed recipe. Source-exact lengths replaced the evaluated 33 mm parameter. The only active feature removed applied a verified zero output-window translation at 33 mm.",
          "native_configuration_edits":events,"native_projected_table_after_edits":native_table,
          "exact_33_mm_source_feature_ids":list(paired),
          "removed_source_ids":sorted(SPARE_IDS | {REGISTRATION}),
          "removed_product_rows":list(OLD_MODES),
          "mode_names":[r["name"] for r in after["configs"]["rows"]],
          "unchanged_occurrences_and_component_placements":True})


if __name__=="__main__":
    select(*(Path(s) for s in sys.argv[1:]))
