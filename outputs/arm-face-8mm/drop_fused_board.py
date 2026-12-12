import FreeCAD as App
p="/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc=App.openDocument(p)
obj=doc.getObject("GBoard_cnc")
if obj:
    doc.removeObject("GBoard_cnc")
for n in ("GCncShield1","GCncShield2","GElbowR","GElbowL"):
    o=doc.getObject(n)
    print(n, "OK" if o else "MISSING", "solids", len(o.Shape.Solids) if o else 0)
doc.saveAs(p)
print("SAVED")
