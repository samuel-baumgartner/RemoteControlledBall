import numpy as np, struct
def load(path):
    b=open(path,'rb').read()
    if b[:5]==b'solid' and b[80:84] and len(b)!=84+50*struct.unpack('<I',b[80:84])[0]:
        tris=[]; cur=[]
        for line in b.decode(errors='ignore').splitlines():
            s=line.split()
            if s and s[0]=='vertex': cur.append([float(x) for x in s[1:4]])
            if len(cur)==3: tris.append(cur); cur=[]
        return np.array(tris)
    n=struct.unpack('<I',b[80:84])[0]
    a=np.frombuffer(b[84:84+50*n],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))
    return a['v'].astype(float)
def mass_props(T):
    v0,v1,v2=T[:,0],T[:,1],T[:,2]
    dv=np.einsum('ij,ij->i',v0,np.cross(v1,v2))/6
    V=dv.sum(); com=(dv[:,None]*(v0+v1+v2)/4).sum(0)/V
    return V,com
