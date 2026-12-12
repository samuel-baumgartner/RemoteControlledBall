"""Static joint/motor torque for the arm when the hands carry the ball (R arm; L is the mirror).
Joint laws (x13 source-map placement_law, rewritten for the u-track drive):
  shoulder B about +x through 0;  elbow Q about ae through Pe;  fold F about +x through Pf (applied innermost first).
  B = tube/1 ; Q = 0.8936 (B - core) ; F = 1.4286 (handtube - B)
  shoulder tube = m_s/6.867 (15T->103T) ; pitch core = m_p/6.867 ; hand tube = m_h * 14/66
Force: vertical ground reaction at the lowest point of the forearm (InstalledPiece044)."""
import sys, json, numpy as np, stl
S='/home/cybersaemi/projects/RemoteControlledBall/work/drive-fix-recovery-2026-12-07/solidcraft-session/stl/'
V=stl.load(S+'InstalledPiece044.stl').reshape(-1,3)
V=V[np.unique(np.round(V,2),axis=0,return_index=True)[1]]
Pf=np.array([116,39.8764460274187,-69.7837805479827]); Pe=np.array([116,24,-42.]); ae=np.array([0,0.868243142124459,0.496138938356834]); ex=np.array([1.,0,0])
def R(a,deg):
    t=np.radians(deg); a=a/np.linalg.norm(a); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def pose(B,Q,F,phi=0.0):
    RF,RQ,RB,RP=R(ex,F),R(ae,Q),R(ex,B),R(ex,phi)
    pts=((V-Pf)@RF.T+Pf); pts=((pts-Pe)@RQ.T+Pe); pts=pts@RB.T; pts=pts@RP.T
    W=RP@RB
    axes=dict(B=(np.zeros(3),RP@ex), Q=(W@Pe, W@ae), F=(W@((RQ@(Pf-Pe))+Pe), W@RQ@ex))
    tip=pts[pts[:,2].argmin()]
    return tip,axes
GR_S, GR_P, GR_H, kQ, kF = 109/12, 103/15, 88/14, 42/47, 10/7
def torques(B,Q,F,Fz,phi=0.0,eta=0.85):
    tip,ax=pose(B,Q,F,phi); f=np.array([0,0,Fz])
    tj={k:float(np.dot(a,np.cross(tip-o,f)))/1000 for k,(o,a) in ax.items()}   # N m (mm->m)
    ms=(tj['B']+kQ*tj['Q']-kF*tj['F'])/(GR_S*eta); mp=-kQ*tj['Q']/(GR_P*eta); mh=kF*tj['F']/(GR_H*eta)
    return tip,tj,dict(shoulder=ms,pitch=mp,hand=mh)
if __name__=='__main__':
    W=3.351*9.81
    print('neutral pose, frame upright, both hands (W/2 each):')
    tip,tj,tm=torques(0,0,0,W/2); print(' tip',tip.round(1),'joint N m',{k:round(v,3) for k,v in tj.items()},'motor N m',{k:round(v,3) for k,v in tm.items()})
    rows=[]
    for B in range(-90,91,5):
        for Q in range(0,51,5):
            for F in range(-35,36,5):
                tip,ax=pose(B,Q,F)
                if tip[2] > -112: continue          # hand must reach below the shell to carry the ball
                _,tj,tm=torques(B,Q,F,W/2)
                rows.append((B,Q,F,tip[2],tm['shoulder'],tm['pitch'],tm['hand']))
    A=np.array(rows); print(len(A),'poses where the hand reaches below the shell')
    for j,n in ((4,'shoulder'),(5,'pitch'),(6,'hand')):
        a=np.abs(A[:,j]); print(f' {n:8s} motor torque, W/2 per hand: median {np.median(a):.3f}  90% {np.percentile(a,90):.3f}  max {a.max():.3f}  at B,Q,F={A[a.argmax(),:3]}')
    json.dump(dict(rows=A.tolist()),open('walk_rows_v3.json','w'))
