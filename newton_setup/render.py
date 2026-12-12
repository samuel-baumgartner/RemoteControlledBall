"""Offscreen software render; run ONLY under isolated Xvfb."""
import os,json
import mujoco,numpy as np
from PIL import Image
from OpenGL.GL import glGetString,GL_RENDERER,GL_VENDOR,GL_VERSION
m=mujoco.MjModel.from_xml_path('outputs/newton-bootstrap/robot.xml');d=mujoco.MjData(m);mujoco.mj_forward(m,d)
r=mujoco.Renderer(m,480,640);c=mujoco.MjvCamera();c.lookat[:]=[0,0,.17];c.distance=.65;c.azimuth=90;c.elevation=-20
r.update_scene(d,camera=c);Image.fromarray(r.render()).save('outputs/newton-bootstrap/neutral.png')
meta={'display':os.environ.get('DISPLAY'),'renderer':str(glGetString(GL_RENDERER)),'vendor':str(glGetString(GL_VENDOR)),'version':str(glGetString(GL_VERSION)),'scope':'software appearance only, no GPU performance evidence'}
for n,q in [('elbowR',.7),('elbowL',.7)]:d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,n)]]=q
mujoco.mj_forward(m,d);r.update_scene(d,camera=c);Image.fromarray(r.render()).save('outputs/newton-bootstrap/closed.png');r.close();open('outputs/newton-bootstrap/render.json','w').write(json.dumps(meta,indent=2));print(meta)
