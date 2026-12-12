exec(open('newton_setup/inspect_cad.py').read().split('r=[]')[0])
for n in ['GElbowR','GCncShield1','Battery','BatteryCase','WSMotor','GCoins']:
 o=d.getObject(n);print(n)
 for i,s in enumerate(o.Shape.Solids):print(i,round(s.Volume,2),list(s.CenterOfMass))
