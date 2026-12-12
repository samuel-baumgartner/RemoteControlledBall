import ctypes as c,json
x=c.CDLL('libX11.so.6');g=c.CDLL('libGL.so.1');P=c.c_void_p
x.XOpenDisplay.restype=P;d=x.XOpenDisplay(None)
g.glXChooseVisual.argtypes=[P,c.c_int,c.POINTER(c.c_int)];g.glXChooseVisual.restype=P
v=g.glXChooseVisual(d,0,(c.c_int*5)(4,5,0,0,0))
g.glXCreateContext.argtypes=[P,P,P,c.c_int];g.glXCreateContext.restype=P
ctx=g.glXCreateContext(d,v,None,1)
# use GLX pbuffer via offscreen? root window visual may match Xvfb default.
x.XDefaultRootWindow.argtypes=[P];x.XDefaultRootWindow.restype=c.c_ulong
w=x.XDefaultRootWindow(d)
g.glXMakeCurrent.argtypes=[P,c.c_ulong,P];assert g.glXMakeCurrent(d,w,ctx)
g.glGetString.restype=c.c_char_p
print(json.dumps({'vendor':g.glGetString(0x1F00).decode(),'renderer':g.glGetString(0x1F01).decode(),'version':g.glGetString(0x1F02).decode(),'display':'isolated Xvfb'},indent=2))
