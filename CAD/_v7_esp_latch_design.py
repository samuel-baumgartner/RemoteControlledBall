"""Exposed long ESP top-edge catch in board-local u/v/n coordinates."""
import ballgen7_screwfree as bg

def geom(p):
 b=bg.board(p,'steck');uc,hw,v0,v1,n0,n1=bg.esp_geom(p);web=bg.pcb_n(p,b)[0];return b,uc,hw,v0,v1,n0,n1,web

def slot(p):
 b,uc,hw,v0,v1,n0,n1,web=geom(p);u=uc+hw+p.board_fit;root=v1-14.5
 return bg.placed(bg.box(u-.2,u+1.9,root+1.3,v1+2.,n0-.3,n1+1.),b['th'])

def leaf(p,release=0.):
 b,uc,hw,v0,v1,n0,n1,web=geom(p);u=uc+hw+p.board_fit;root=v1-14.5;tip=v1+.2
 def shift(v):return release*max(0.,min(1.,(v-root)/(tip-root)))**2
 vv=[root-1.3+(v1+1.-root+1.3)*i/40 for i in range(41)]
 polygon=[(u+shift(v),v)for v in vv]+[(u+.8+shift(v),v)for v in reversed(vv)]
 body=bg.prism(polygon,'xy',n0-.1,n1+.1)
 hook=bg.box(uc+hw-.6+release,u+.8+release,v1+.2,v1+1.,n0-.1,n1+.1)
 anchor=bg.box(u-.1,u+2.6,root-1.3,root+1.3,web+1.2,n1+.2)
 rail=bg.box(u-.1,u+2.6,root-1.3,v1-3.,web+1.2,n0-.3)
 return bg.placed(bg.fuse([anchor,rail,body,hook]),b['th'])
