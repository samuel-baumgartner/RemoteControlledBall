import json,zipfile,hashlib,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
NUMBER=re.compile(rb'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$')
def payloads(path):
 with zipfile.ZipFile(path)as z:return {n:z.read(n)for n in z.namelist()if n.endswith('.brp')}
def canonical(data):
 out=[]
 for t in data.split():
  if NUMBER.match(t):
   x=round(float(t),10);out.append((format(x,'.10f')if x else '0').encode())
  else:out.append(t)
 return hashlib.sha256(b' '.join(out)).hexdigest()
def compare(old,new):
 assert set(old)==set(new);maximum=0.;changed=[]
 for n in old:
  if old[n]==new[n]:continue
  changed.append(n);aa=old[n].split();bb=new[n].split();assert len(aa)==len(bb),(n,'structure/token count')
  for a,b in zip(aa,bb):
   if a==b:continue
   if re.fullmatch(rb'[01]{7}',a) and re.fullmatch(rb'[01]{7}',b) and a[3:]==b[3:]:continue # OCCT Free/Modified/Checked cache flags only; geometric/orientation flags remain identical
   assert NUMBER.match(a) and NUMBER.match(b),(n,'nonnumeric structural change',a,b)
   diff=abs(float(a)-float(b));maximum=max(maximum,diff);assert diff<1e-9,(n,'geometry value change',diff)
 return maximum,changed
