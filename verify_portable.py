"""Offline verifier for portable Mend runs; uses a trusted fixture's state reader."""
import importlib.util,json,sys,hashlib
from pathlib import Path
root=Path(sys.argv[1]).resolve()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
errors=[];frozen=json.loads((root/'frozen-sha256.json').read_text())
for f,h in frozen.items():
 if hashlib.sha256((root/f).read_bytes()).hexdigest()!=h:errors.append('seal:'+f)
spec=importlib.util.spec_from_file_location('trusted_reader',root/'candidate.py');target=importlib.util.module_from_spec(spec);spec.loader.exec_module(target)
n=0;held=[]
for p in root.glob('*-grades.json'):
 d=json.loads(p.read_text())
 for r in d['grades']:
  actual=target.inspect(r['trial'],str(root/'ledger.sqlite'));same=canon(actual)==canon(r['observed']) and canon(actual)==canon(r['independent']);correct=canon(actual)==canon(r['expected'])
  if not same or r['passed']!=correct or r['future_agi']!=correct:errors.append(r['trial'])
  if d['stage']=='heldout':held.append(r['passed'])
  n+=1
decision=json.loads((root/'decision.json').read_text())
if decision['decision']=='VERIFIED' and (not all(held) or len(held)!=decision['total']):errors.append('invalid promotion')
print(json.dumps({'operations':n,'heldout':held,'errors':errors,'decision':decision['decision']},indent=2));sys.exit(bool(errors))
