"""Fit a colored V8 assembly with the camera outside its complete bounds."""
import re
import time
import FreeCAD as App
import FreeCADGui as Gui


def reset_camera(doc,names):
    view=Gui.activeDocument().activeView()
    view.setCameraType('Orthographic')
    view.viewAxonometric()
    settle_gui(2.)
    view.fitAll()
    settle_gui(2.)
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
    settle_gui(.5)
    assert_camera(view,bounds)
    return view


def settle_gui(seconds):
    stop=time.monotonic()+seconds
    while time.monotonic()<stop:
        Gui.updateGui()
        time.sleep(.05)


def assert_camera(view,bounds):
    camera=view.getCamera()
    def field(name):
        match=re.search(r'(?m)^\s*'+name+r'\s+([^\n]+)',camera)
        if not match:raise RuntimeError('Missing camera field '+name)
        return [float(v) for v in match.group(1).split()]
    position=App.Vector(*field('position'));focal=field('focalDistance')[0]
    near=field('nearDistance')[0];far=field('farDistance')[0]
    actual=(position-bounds.Center).Length
    if actual<bounds.DiagonalLength or abs(actual-focal)>.03 or not 0<near<actual<far:
        raise RuntimeError('Camera remains inside or has invalid orbit/clipping: '+camera)
    return {'position':list(position),'distance':actual,'focal_distance':focal,'near':near,'far':far}
