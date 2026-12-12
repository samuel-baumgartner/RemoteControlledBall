"""Compile latest policy.h and compare its actual C++11 actor to JSON and PyTorch."""
import hashlib,json,subprocess
from pathlib import Path
import numpy as np
import torch
O=Path(__file__).resolve().parent
torch.set_num_threads(1)
model=json.loads((O/'policy.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(O/'policy.json') in (O/'policy.h').read_text(), 'stale header'
assert sha(O/'policy-plumbing.pt')==model['provenance']['checkpoint_sha256'], 'stale JSON'
subprocess.run(['g++','-O2','-std=c++11',str(O/'policy_runner.cpp'),'-o',str(O/'policy_runner')],check=True)
x=np.random.default_rng(12).normal(size=(40,48)).astype(np.float32)
y=(x-np.array(model['observation_mean'],dtype=np.float32))/np.array(model['observation_std'],dtype=np.float32)
if model['observation_clip'] is not None:y=np.clip(y,-model['observation_clip'],model['observation_clip'])
for layer in model['layers']:
 y=y@np.array(layer['weights'],dtype=np.float32).T+np.array(layer['bias'],dtype=np.float32)
 if layer['activation']=='tanh':y=np.tanh(y)
 elif layer['activation']=='relu':y=np.maximum(y,0)
y=np.clip(y,model['action_low'],model['action_high'])
s=torch.load(O/'policy-plumbing.pt',map_location='cpu',weights_only=True)
ref=torch.tanh(torch.nn.functional.linear(torch.tanh(torch.nn.functional.linear(torch.from_numpy(x),s['0.weight'],s['0.bias'])),s['2.weight'],s['2.bias'])).detach().numpy()
inputs='\n'.join(' '.join(format(float(v),'.9g') for v in row) for row in x)+'\n'
p=subprocess.run([str(O/'policy_runner')],input=inputs,text=True,capture_output=True,check=True)
cpp=np.array([[float(v) for v in row.split()] for row in p.stdout.splitlines()])
assert cpp.shape==ref.shape
err=float(np.max(np.abs(cpp-y)));torch_err=float(np.max(np.abs(cpp-ref)))
result={'passed':bool(np.isfinite(cpp).all() and max(err,torch_err)<1e-6),'samples':len(x),'max_abs_error':err,'max_abs_error_vs_pytorch':torch_err,'compiler':'g++ -O2 -std=c++11','comparison':'actual latest policy.h vs JSON deterministic actor and trained PyTorch checkpoint','policy_json_sha256':sha(O/'policy.json'),'policy_header_sha256':sha(O/'policy.h'),'checkpoint_sha256':sha(O/'policy-plumbing.pt'),'exporter_sha256':sha(O/'export_esp_policy.py')}
(O/'cpp-policy-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
assert result['passed'], 'C++ actor equivalence failed'
