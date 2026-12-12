import os,sys,json
from pathlib import Path
src=Path(__file__).with_name('_v7_integral_loading.py');prefix=src.read_text().split("write()\ndef batch")[0];exec(compile(prefix,str(src),'exec'),globals())
sh={'frame':frame};pairs=[]
for lift in(0.,1.,2.,3.,4.,5.,6.):
 os.environ['V7_LOADING_LIFT']=str(lift)
 for sg in(-1,1):
  name=str(lift)+'_'+str(sg);sh[name]=lead_at(sg,0.);pairs.append((name,'frame'))
 pairs.append((str(lift)+'_-1',str(lift)+'_1'))
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':b,'volume':v.volume}for(a,b),v in zip(pairs,rr)];(O/'integral_loading_search.json').write_text(json.dumps({'rows':rows,'leads':r['lead_shapes']},indent=2));print(rows)
