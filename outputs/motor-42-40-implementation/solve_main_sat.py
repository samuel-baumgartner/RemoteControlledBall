"""Continuous SE(3) constructive allocation. Approximate screen, NEVER acceptance."""
import numpy as np,json,itertools,time
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.sparse import lil_matrix
from pathlib import Path
P=Path(__file__).resolve().parent
N=['WSMotor','SideMotorR','SideMotorL','PitchR','PitchL','HandR','HandL']
raw=json.loads((P/'scratch/fixed-points-refined.json').read_text())
p=np.array(raw['points']);_,ii=np.unique(np.round(p/2),axis=0,return_index=True);p=p[ii]
# Main source retained. fixed obstacle cloud includes its full stock solid and MainGear.
# Component OBB envelopes include connector and conservative wire reserve.
off=np.array([[0,0,0],[21.5,0,0],[34.75,0,0],[-14,0,-25]])
half=np.array([[20,21.15,21.15],[1.5,12,12],[11.75,2.5,2.5],[6,7,4.5]])
corners=np.array(list(itertools.product([-1,1],repeat=3)))
local=(off[:,None,:]+half[:,None,:]*corners).reshape(-1,3)
# 4 OBBs used independently, not a single bounding box enclosing the entire motor.
CB=list(itertools.product(range(4),repeat=2));pairs=list(itertools.combinations(range(8),2))
K=len(p); per=K+len(local);total=7*per+len(pairs)*16
sp=lil_matrix((total,42),dtype=int)
for i in range(7):sp[i*per:(i+1)*per,i*6:(i+1)*6]=1
for k,(i,j) in enumerate(pairs):
 for z in [i,j]:
  if z<7:sp[7*per+k*16:7*per+(k+1)*16,z*6:(z+1)*6]=1
sp=sp.tocsr()
def residual(x):
 q=x.reshape(7,6);R=Rotation.from_rotvec(q[:,3:]).as_matrix();cent=np.vstack([q[:,:3],[-.197931598903462,-30.6417777248,25.7115043875]]);R=np.concatenate([R,Rotation.from_euler('x',50,degrees=True).as_matrix()[None,:,:]])
 res=[]
 C=cent[:,None,:]+np.einsum('nij,kj->nki',R,off)
 for i in range(7):
  loc=(p-cent[i])@R[i]
  sdf=np.max(np.abs(loc[:,None,:]-off[None,:,:])-half[None,:,:],axis=2)
  res.extend(np.maximum(1.1-np.min(sdf,axis=1),0))
  verts=local@R[i].T+cent[i];res.extend(np.maximum(np.linalg.norm(verts,axis=1)-93.0,0)*2)
 for i,j in pairs:
  axes=np.concatenate([R[i].T,R[j].T,np.cross(R[i].T[:,None,:],R[j].T[None,:,:]).reshape(9,3)])
  norms=np.linalg.norm(axes,axis=1);axes=axes/np.maximum(norms[:,None],1e-10)
  for a,b in CB:
   gap=np.abs(axes@(C[i,a]-C[j,b]))-np.abs(axes@R[i])@half[a]-np.abs(axes@R[j])@half[b]
   gap[norms<1e-6]=-1e6
   res.append(max(1.2-np.max(gap),0)*12)
 return np.array(res)
rng=np.random.default_rng(514);best=1e99
# Structured rings around retained main/electronics. Every coordinate remains free.
initial=np.array([[0,39.25,-33],[25.75,-24.09,-26.75],[-25.75,-24.09,-26.75],[44,22,1],[-44,22,1],[0,29,24],[-44,-27,21]],float)
start=time.time()
for trial in range(2):
 q=np.zeros((7,6));q[:,:3]=initial+rng.normal(0,3,(7,3));q[:,3:]=np.array([[0,0,np.pi/2],[0,0,0],[0,0,np.pi],[0,0,0],[0,0,np.pi],[0,0,np.pi/2],[0,0,np.pi]])+rng.normal(0,.15,(7,3))
 if (trial%3<2) and (P/'scratch/pose-constructive.json').exists():
  q=np.array(json.loads((P/'scratch/pose-constructive.json').read_text())['q']);q[:,:3]+=rng.normal(0,5,(7,3));q[:,3:]+=rng.normal(0,.3,(7,3))
 sol=least_squares(residual,q.ravel(),jac_sparsity=sp,max_nfev=220,ftol=1e-5,xtol=1e-5,gtol=1e-4,verbose=0)
 r=residual(sol.x);score=float(r@r)
 print(trial,round(score,4),'max',round(float(r.max()),4),'seconds',round(time.time()-start),flush=True)
 if score<best:
  best=score;(P/'scratch/pose-constructive.json').write_text(json.dumps({'names':N,'q':sol.x.reshape(7,6).tolist(),'score':score,'max':float(r.max()),'accepted':False,'points':len(p)},indent=2))
 if r.max()<1e-4:break
