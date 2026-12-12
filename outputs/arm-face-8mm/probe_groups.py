"""Print who owns the shell, and which groups are hidden by default."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def main():
    doc = App.openDocument(PATH)
    for name in ("ShellRightJ", "ShellLeftJ", "Shell", "ShellAssembly", "Pendulum"):
        obj = doc.getObject(name)
        print(name, None if obj is None else obj.TypeId, flush=True)
        if obj is None:
            continue
        parents = getattr(obj, "Parents", [])
        print("  parents", [(p.Name, p.TypeId) for p, _ in parents], flush=True)
        print("  inlist", [o.Name for o in obj.InList], flush=True)
        group = getattr(obj, "Group", None)
        if group:
            print("  group", [o.Name for o in group][:40], "count", len(group), flush=True)
    print("--- parts and groups ---", flush=True)
    for obj in doc.Objects:
        if obj.TypeId in ("App::Part", "App::DocumentObjectGroup", "App::Link"):
            kids = [o.Name for o in getattr(obj, "Group", [])]
            print(obj.Name, obj.TypeId, kids[:12], "n", len(kids), flush=True)


main()
