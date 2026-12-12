import time
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional as bg
r=Path(__file__).parent;d=App.openDocument(str(r/'functional_v8'/'checkpoint.FCStd'));p=bg.P(d.Params)
coin=bg.ry(d.GCoins.Shape,90)
old=bg.fuse

def instrument(shapes):
 shapes=list(shapes)
 band_union=len(shapes)>15 and all(s.BoundBox.YLength<7 for s in shapes)
 if band_union:
  print('UNION_INPUT',len(shapes),'valid',[s.isValid() for s in shapes],'volumes',[s.Volume for s in shapes],flush=True)
  comp=Part.makeCompound(shapes)
  print('COMPOUND_COIN_MISS',coin.cut(comp).Volume,flush=True)
  for i,s in enumerate(shapes):
   if s.BoundBox.YMin<59 and s.BoundBox.YMax>34:
    print('BAND_COVERAGE',i,s.BoundBox.YMin,s.BoundBox.YMax,'coin_common',coin.common(s).Volume,'saved_missing',s.cut(d.GArmSweep.Shape).Volume,flush=True)
 result=old(shapes)
 if band_union:print('FUSED_COIN_MISS',coin.cut(result).Volume,'fusedV',result.Volume,flush=True)
 return result
bg.fuse=instrument
start=time.monotonic();s=bg.arm_sweep(p)
print('FRESH_SWEEP',time.monotonic()-start,'vol',s.Volume,'coin_miss',coin.cut(s).Volume,'savedV',d.GArmSweep.Shape.Volume,flush=True)
