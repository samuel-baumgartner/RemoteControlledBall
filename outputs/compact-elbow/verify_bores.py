from build_compact_elbow import *
p=parts();r={}
for name,c,a,b in [('arm',H1,96,131),('link',H1,96,131),('idler',H1,96,131),('link',H2,100,126),('fore',H2,100,126)]:
 v=p[name].common(cyl(3.19,a,b,c)).Volume;r[name+str(tuple(c))]=v;assert v<1e-6,(name,v)
for name,c,a,b in [('pin1',H1,97,129),('pin2',H2,103,124)]:
 hole=Part.makeCylinder(.79,12,V(b-1.2,c.y-6,c.z),V(0,1,0));v=p[name].common(hole).Volume;r[name+' crossdrill']=v;assert v<1e-6
r['radial_fit_mm']=.2;r['cotter_radial_fit_mm']=.2
(ROOT/'validation_bores.json').write_text(json.dumps(r,indent=2));print(r)
