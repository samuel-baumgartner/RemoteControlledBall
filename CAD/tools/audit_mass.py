"""Read-only CAD mass audit. Run with FreeCADCmd (QT_QPA_PLATFORM=offscreen).
Uses legacy version-specific BOM estimates and saved neutral CAD geometry; never saves documents.
S is the transverse pendulum first moment in kg mm. Lean assumes a centred shell,
free pitch equilibration and configured travel, without collision or dynamic validation.
Motor COM assumes uniform CAD volume; printed density comes from older slicer estimates.
Ball.FCStd lacks the parameter/BOM mapping and is excluded. Concept mappings are provisional.
"""
import sys,json,glob,math,importlib,textwrap,os,pathlib
sys.path[:0]=['/app/freecad/Mod/PartDesign','/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen']
import FreeCAD as App, Part, InvoluteGearFeature
ROOT=str(pathlib.Path(__file__).resolve().parents[1])+'/'
V=App.Vector
results=[]
errors=[]
def com(s):
 sol=s.Solids
 vol=sum(a.Volume for a in sol)
 return sum((a.CenterOfMass*a.Volume for a in sol),V())/vol if vol else V()
for fn in sorted(glob.glob(ROOT+'Ball*.FCStd')):
 if fn.endswith('/Ball.FCStd'):continue
 try:
  d=App.openDocument(fn); P=d.getObject('Params'); g=d.getObject
  def sh(n):
   obj=g(n);shape=obj.Shape.copy()
   parent=obj.getParentGeoFeatureGroup()
   while parent is not None:
    shape.Placement=parent.Placement.multiply(shape.Placement)
    parent=parent.getParentGeoFeatureGroup()
   return shape
  variant=next((i for i in [4,5,6,7,8] if 'Ball_v'+str(i) in fn),None)
  if variant:
   base=5 if variant == 8 else min(variant,6)
   bg=importlib.import_module('ballgen'+str(base));p=bg.P(P)
   src=open(ROOT+'_v'+str(base)+'_chk.py').read()
   block=src.split('if cfg.get("mass", True):')[1].split('    tot = ')[0]
   mot0=sh('WSMotor')
   exec(textwrap.dedent(block))
   # v8 uses the v5 weight-shift layout with added geared side arms.
   if variant == 8:
    for n in ['GArmGearR','GArmGearL','GArmPinionR','GArmPinionL']:
     if g(n):parts.append((n,sh(n),('rho',0.9 if 'Pinion' in n else 0.85),'fix'))
   # Include detached motor lids absent from the legacy checklist.
   for n in ['GArmLidR','GArmLidL']:
    if g(n):parts.append((n,sh(n),('rho',0.85),'fix'))
   if variant in (7, 8):
    # The latest refits contain physical coin solids even without legacy arm_pack.
    parts=[q for q in parts if q[0] not in ('cradle coins','arm coins')]
    coins=sh('GCoins')
    if coins.Volume > 1:parts.append(('actual carriage coins',coins,('g',3.0*len(coins.Solids)),'arm'))
    if g('GArmPlateScrewsR'):
     parts=[q for q in parts if q[0]!='plate screws']
    for ob in d.Objects:
     n=ob.Name
     metal=(n.startswith(('GCapScrew','GArmPlateScrews','GArmRetainer','GArmPinionScrew','GArmGrub')) or n in ('GMainGrub','GWSGrub','GWSFixedRetainer'))
     plastic=n.startswith(('GCoinRetainer','GOutputSpacer','GArmSpacer','GBearingSpacer','GAxleClamp'))
     if metal or plastic:
      moving=n.startswith(('GCoinRetainer','GArmPlateScrews')) or (n=='GWSGrub' and variant!=8)
      parts.append((n,sh(n),('rho',7.85 if metal else .9),'arm' if moving else 'fix'))
   limit=float(P.swing_max);neg=float(getattr(P,'swing_max_neg',P.swing_max))
  else:
   cfg={};src=open(ROOT+'_v31_mass.py').read()
   exec(src[src.index('RHO = '):src.index('tot = ')])
   # Use both ends, not a doubled mass at only one bearing/switch.
   parts=[q for q in parts if q[1] not in ['PoleBearingR','GSwitchA','GSwitchHolderA']]
   for n,m in [('PoleBearingR',6),('PoleBearingL',6),('GSwitchA',1),('GSwitchB',1)]:
    parts.append((n,n,('g',m),'fix'))
   for n in ['GSwitchHolderA','GSwitchHolderB']:
    parts.append((n,n,('rho','holder'),'fix'))
   parts=[(a,sh(n),(k,RHO[v] if k=='rho' else v),b) for a,n,(k,v),b in parts if g(n) and not sh(n).isNull()]
   limit=float(P.shift_max);neg=limit
  totals={'fix':V(),'arm':V()}; masses={'fix':0.,'arm':0.}; detail=[]
  for name,s,(kind,val),body in parts:
   if s.isNull():continue
   m=(val*s.Volume/1000 if kind=='rho' else val)/1000
   c=com(s);b='fix' if body=='fix' else 'arm'; totals[b]+=c*m;masses[b]+=m
   detail.append([name,m,[c.x,c.y,c.z],b])
  f=totals['fix'];a=totals['arm'];q=f+a
  def lean(t):
   if variant:
    r=math.radians(t);x=f.x+a.x*math.cos(r)-a.z*math.sin(r);z=f.z+a.x*math.sin(r)+a.z*math.cos(r)
   else:x=q.x+masses['arm']*t;z=q.z
   return math.degrees(math.atan2(x,math.hypot(q.y,z)))
  angles=[-neg+(limit+neg)*i/2000 for i in range(2001)]
  vals=[lean(t) for t in angles]
  rec=dict(file=fn.split('/')[-1],S=math.hypot(q.y,q.z),lean_min=min(vals),lean_max=max(vals),neutral=lean(0),limit=[-neg,limit],moment=[q.x,q.y,q.z],mass=masses,parts=detail)
  results.append(rec);print('RESULT',json.dumps({k:v for k,v in rec.items() if k!='parts'}),flush=True)
  App.closeDocument(d.Name)
 except Exception as e:
  import traceback;traceback.print_exc();print('ERROR',fn,str(e),flush=True);errors.append(fn)
if errors: raise RuntimeError('Incomplete mass audit: '+str(errors))
outdir=pathlib.Path(os.environ.get('REMOTE_OUTPUT_DIR',ROOT))
json.dump(results,open(outdir/'mass_audit.json','w'),indent=2)
