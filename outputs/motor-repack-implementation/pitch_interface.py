from pathlib import Path
exec((Path(__file__).parent/'packing.py').read_text().split('# Discrete translated')[0])
r={}
for n in ['PitchR','PitchL','HandR','HandL']:
 s=M[n];r[n]={'bounds':bb(s),'volume':s.Volume,'valid':s.isValid(),'solids':len(s.Solids),'cylinders':[{'radius':f.Surface.Radius,'axis':list(f.Surface.Axis),'center':list(f.Surface.Center),'bounds':bb(f)} for f in s.Faces if isinstance(f.Surface,Part.Cylinder)]}
(ROOT/'motor-interface.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
