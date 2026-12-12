"""Shield delta guard: compare every pre-existing object's geometry and properties."""
import hashlib

def freeze(v):
 if type(v).__module__=='InvoluteGearFeature':return (type(v).__module__,type(v).__name__,freeze(vars(v)))
 if type(v).__name__=='Material':return tuple((k,repr(getattr(v,k))) for k in ['AmbientColor','DiffuseColor','EmissiveColor','SpecularColor','Shininess','Transparency'] if hasattr(v,k))
 if hasattr(v,'Name') and hasattr(v,'Document'):return ('Object',v.Name)
 if isinstance(v,(tuple,list)):return tuple(freeze(x) for x in v)
 if isinstance(v,dict):return tuple(sorted((k,freeze(x)) for k,x in v.items()))
 if hasattr(v,'toMatrix'):return tuple(v.toMatrix().A)
 if hasattr(v,'Value'):return (type(v).__name__,v.Value)
 return repr(v)

def snapshot(d):
 out={}
 for o in d.Objects:
  props={}
  for p in o.PropertiesList:
   if p=='Shape':continue
   try:props[p]=freeze(getattr(o,p))
   except Exception as e:props[p]=('Unreadable',str(e))
  out[o.Name]={'props':props,'shape':o.Shape if hasattr(o,'Shape') else None,'local_vertices':sorted(tuple(round(t,8) for t in o.Placement.inverse().multVec(v.Point)) for v in o.Shape.Vertexes) if hasattr(o,'Shape') else None,'parents':sorted(p.Name for p in o.InList)}
 return out

def compare(d,before,allowed):
 errors=[]
 for n,state in before.items():
  o=d.getObject(n)
  if o is None:errors.append([n,'removed']);continue
  for p,old in state['props'].items():
   if (n,p) in allowed:continue
   try:new=freeze(getattr(o,p))
   except Exception as e:new=('Unreadable',str(e))
   if new!=old:errors.append([n,p,str(old)[:100],str(new)[:100]])
  if (n,'Shape') not in allowed and state['shape'] is not None and o.TypeId!='App::Part':
   a=state['shape'];b=o.Shape
   if (n,'Placement') in allowed:
    verts=sorted(tuple(round(t,8) for t in o.Placement.inverse().multVec(v.Point)) for v in b.Vertexes)
    old=state['local_vertices']
    if len(verts)!=len(old) or max((abs(x-y) for u,v in zip(old,verts) for x,y in zip(u,v)),default=0)>1e-7:errors.append([n,'local vertex geometry changed',old,verts])
    if abs(a.Volume-b.Volume)>1e-6 or len(a.Faces)!=len(b.Faces):errors.append([n,'size/topology changed'])
    continue
   # Identical TopoShape handles before save; serialization string after reopening.
   if not a.isSame(b):
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'spatial-elbow-cord'))
    from brep_preservation import compare as cb
    # Placement is an explicitly allowed delta on the two unchanged envelopes.
    if (n,'Placement') in allowed:
     import FreeCAD as A
     a=a.copy();b=b.copy();a.Placement=A.Placement();b.Placement=A.Placement()
    try:cb({n:a.exportBrepToString().encode()},{n:b.exportBrepToString().encode()})
    except Exception as e:errors.append([n,'Shape BREP differs',str(e)])
 return errors
