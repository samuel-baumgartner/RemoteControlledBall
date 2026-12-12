from math import cos, sin
from context import RECIPES, Session, WORK, read
from build import cross, xyz_sum
from handoff_native import dump

with Session("sweep-probe") as sc:
    recipe = read(RECIPES)[-1]["lanes"]["B"]["recipe"]
    path = sc.execute("sketch.create3d",name="Path")
    print(path,flush=True)
    curves=[]
    for index,piece in enumerate(recipe):
        if piece[0]=="line":
            _,a,b,length=piece
            result = sc.execute("sketch.line3d",points=[a,b])
        else:
            _,c,r,t,angle,radius=piece
            pts = [xyz_sum(c,[cos(x)*u+sin(x)*v for u,v in zip(r,t,strict=True)],radius)
                   for x in (0,angle/2,angle)]
            result = sc.execute("sketch.arc3d",start=pts[0],through=pts[1],end=pts[2])
        print(result,flush=True)
        curves.append(result["curves"][0])
    sc.execute("sketch.finish")
    _,a,b,length=recipe[0]
    _,c,radial,tangent,angle,radius=recipe[1]
    normal = cross(radial,tangent)
    result = sc.execute("sketch.create",plane={"origin":a,"x_dir":radial,"y_dir":normal},name="Profile")
    print(result,flush=True)
    print(sc.execute("sketch.circle.center",center=[0,0],radius=1.85),flush=True)
    sc.execute("sketch.finish")
    print(sc.execute("solid.sweep",sketch="Profile",path_sketch="Path",path=curves,
                     body_name="Jacket",name="Analytic sweep"),flush=True)
    print(dump(sc,["Jacket"]),flush=True)
    sc.execute("file.export",path=str(WORK/"sweep-probe.step"),bodies=["Jacket"])
    sc.save(WORK/"sweep-probe.sc")
