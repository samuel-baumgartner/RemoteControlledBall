"""Exercise cumulative service phase boundaries in one freshly opened full document."""
from pathlib import Path
import sys

from configure import Session, inspected, metrics, state
from integrate import DRIVES, digest, doc, index, read, write
from replay import settings, staged_plan

SUBSET=("InstalledPiece291","InstalledPiece292","AxialRightBayFrame","HandRUpperJaw",
        "BatteryStock","V78XT60Female","SideRStator","InstalledPiece220",
        "SteckOpenTray","StepdownOpenTray","StepdownStock","WSServiceFork","InstalledPiece181")


def walk(source,mapping,destination):
    report={"archive_sha256":digest(source),"scope":"fresh complete model, phase boundary placements",
            "forward":[],"reverse":[]}
    model=doc(source)
    params={n:r["expr"] for n,r in index(model,"params","name").items() if not r.get("model")}
    with Session("complete-saved-full-assembly-traversal",source=source) as sc:
        start=state(sc,mapping,"Operating")
        focus=metrics(sc,SUBSET)
        report["default_open_body_count"]=start["body_count"]
        write(destination,report)
        # The full default and indexed rows switch in the actual complete
        # document. Detailed narrow-phase checking uses the saved projections.
        sc.execute("config.activate",row="Service")
        service=state(sc,mapping,"Service")
        report["service_open_body_count"]=service["body_count"]
        report["service_belts_exact_names"]=service["active_belts"]
        write(destination,report)
        plan=staged_plan()
        configs={}
        for phase in (*"ABCDEFGH","bay"):
            entry,items,mode=plan[phase]
            controls={k:v for k,v in entry.items() if k in params}
            for step in items:
                controls.update(step["controls"])
            if phase=="G":
                assert controls["Mini560ServiceSeparated"] == "1"
            if phase not in "ABC":
                mode="Service with tilted pack"
            configs[phase]=(mode,controls)
        active="Service"
        names=tuple(params)
        last={}
        def apply(mode, controls):
            nonlocal active,last
            if mode!=active:
                sc.execute("config.activate",row=mode)
                active=mode
            updates={k:controls.get(k,params[k]) for k in last.keys()|controls.keys()
                     if controls.get(k,params[k])!=last.get(k,params[k])}
            settings(sc,updates)
            last=controls
            wires=("Pack A section 01 | tilted route","Pack B section 11 | tilted route") if "tilted" in mode else (
                "Pack A section 01","Pack B section 11")
            return metrics(sc,[*SUBSET,*wires])
        for phase,(mode,controls) in configs.items():
            state_at_boundary=apply(mode,controls)
            report["forward"].append({"phase":phase,"row":mode,"settings":controls,
                                      "readback":state_at_boundary})
            write(destination,report)
        for row in reversed(report["forward"][:-1]):
            rec=apply(row["row"],row["settings"])
            report["reverse"].append({"phase":row["phase"],"exact_native_match":rec==row["readback"]})
            write(destination,report)
        apply("Service",{})
        sc.execute("config.activate",row="Operating")
        assert state(sc,mapping,"Operating")["measurements"]==start["measurements"]
        assert metrics(sc,SUBSET)==focus
        report["native_default_restored_exactly"]=True
        write(destination,report)


if __name__=="__main__":
    src,mapping,dest=sys.argv[1:]
    walk(Path(src),read(mapping),Path(dest))
