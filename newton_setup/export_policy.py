import json,torch,hashlib
from pathlib import Path
O=Path('outputs/newton-bootstrap');s=torch.load(O/'policy-plumbing.pt',map_location='cpu',weights_only=True)
channels=['pitch_rad','roll_rad']+['requested_count_rad_'+n for n in ['chassis','swing','shoulderR','elbowR','forearmR','shoulderL','elbowL','forearmL']]+['previous_action_drive','previous_action_swing']
names=[f'history_{i}_'+n for i in range(4) for n in channels]
x=dict(schema_version=1,observation_names=names,observation_mean=[0.]*48,observation_std=[1.]*48,observation_clip=None,layers=[dict(weights=s['0.weight'].tolist(),bias=s['0.bias'].tolist(),activation='tanh'),dict(weights=s['2.weight'].tolist(),bias=s['2.bias'].tolist(),activation='tanh')],action_low=[-1.,-1.],action_high=[1.,1.],provenance={'checkpoint_sha256':hashlib.sha256((O/'policy-plumbing.pt').read_bytes()).hexdigest(),'normalization':'identity frozen; no input normalization or epsilon was applied during training','deterministic_actor':'tanh(mean of trained Normal policy); exploration std .3 excluded','claim':'768-transition plumbing smoke; not a demonstrated driving policy','history_order':'0 oldest,3 newest; current action becomes previous action for next decision'})
(O/'policy.json').write_text(json.dumps(x,indent=2))
# Exact exported deterministic actor check against torch.
import numpy as np
rng=np.random.default_rng(12);a=rng.normal(size=(32,48)).astype(np.float32);ref=torch.tanh(torch.nn.functional.linear(torch.tanh(torch.nn.functional.linear(torch.from_numpy(a),s['0.weight'],s['0.bias'])),s['2.weight'],s['2.bias'])).detach().numpy();y=a
for l in x['layers']:y=np.tanh(y@np.array(l['weights'],dtype=np.float32).T+np.array(l['bias'],dtype=np.float32))
err=float(np.max(np.abs(y-ref)));(O/'policy-export-check.json').write_text(json.dumps({'passed':err<1e-6,'max_abs_error':err,'samples':32,'scope':'JSON deterministic mean export vs PyTorch, C++ exporter separately tested by parent'},indent=2));print('export error',err)
if not np.isfinite(err) or err>=1e-6:raise RuntimeError('Exported policy differs from the trained deterministic actor')
