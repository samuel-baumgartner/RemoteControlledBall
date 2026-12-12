"""Fit a colored V8 assembly with the camera outside its complete bounds."""
import re
import time
import FreeCAD as App
import FreeCADGui as Gui


def reset_camera(doc,names):
    view=Gui.activeDocument().activeView()
    view.setCameraType('Orthographic')
    view.viewAxonometric()
    Gui.updateGui()
    view.fitAll()
    for _ in range(20):
        Gui.updateGui();time.sleep(.1)
    bounds=App.BoundBox()
    for name in names:
        obj=doc.getObject(name)
        shape=obj.Shape.copy()
        shape.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(shape.Placement)
        bounds.add(shape.BoundBox)
    distance=max(500.,5*bounds.DiagonalLength)
    outward=view.getCameraOrientation().multVec(App.Vector(0,0,1))
    position=bounds.Center+outward*distance
    camera=view.getCamera()
    values={'position':' '.join(str(float(v)) for v in position),'focalDistance':str(distance),
            'nearDistance':str(max(1.,distance-bounds.DiagonalLength)),
            'farDistance':str(distance+bounds.DiagonalLength)}
    for field,value in values.items():
        pattern=r'(?m)^(\s*'+field+r')\s+[^\n]+'
        if re.search(pattern,camera):camera=re.sub(pattern,lambda m:m.group(1)+' '+value,camera)
        else:
            close=camera.rfind('}')
            camera=camera[:close]+'  '+field+' '+value+'\n'+camera[close:]
    view.setCamera(camera)
    view.redraw();Gui.updateGui()
    time.sleep(.2);Gui.updateGui()
    actual=view.getCamera()
    def field(name):
        m=re.search(r'(?m)^\s*'+name+r'\s+([^\n]+)',actual)
        return [float(x) for x in m.group(1).split()] if m else []
    pos=field('position');focal=field('focalDistance');near=field('nearDistance');far=field('farDistance')
    dist=(App.Vector(*pos)-bounds.Center).Length if len(pos)==3 else 0
    if not(focal and near and far and dist>2*bounds.DiagonalLength and abs(focal[0]-dist)<.01 and near[0]>0 and near[0]<dist-bounds.DiagonalLength/2 and far[0]>dist+bounds.DiagonalLength/2):
        raise RuntimeError('Outside-bounds camera did not persist after pending view events: '+actual)
    return view
