import json,time,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parents[1]
base='http://127.0.0.1:8765'
req=urllib.request.Request(base+'/api/run',data=json.dumps({'release':'M01','custom':{'stock':14,'quantity':14,'repeat':True}}).encode(),headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req) as r:rid=json.load(r)['id']
for _ in range(150):
 with urllib.request.urlopen(base+'/api/run/'+rid) as r:j=json.load(r)
 if j['status']!='running':break
 time.sleep(1)
assert j['result']['decision']=='VERIFIED' and j['result']['additional_case_passed']==1,j
p=root/'runs'/rid
trace=json.loads((p/'future-agi-trace.json').read_text());spans=trace['spans'];names=[x['name'] for x in spans];assert names.count('mend.verify')==1 and names.count('mend.mcp.proposal')==1 and names.count('mend.native_optimizer')==1
assert names.count('mend.mcp.candidate')==len([e for e in j['events'] if e['kind']=='candidate'])
ids={x['span_id'] for x in spans};assert all(x['parent_span_id'] in ids or x['parent_span_id'] is None for x in spans);assert len({x['trace_id'] for x in spans})==1
assert all(x['end_ns']>=x['start_ns'] for x in spans);assert all(not any('input' in k or 'output' in k or 'secret' in k for k in x['attributes']) for x in spans)
out={'run':rid,'spans':len(spans),'candidate_spans':names.count('mend.mcp.candidate'),'distinct_trace_ids':len({x['trace_id'] for x in spans}),'result':j['result'],'source':'Actual live local model, native MCP, Future AGI evaluation and local FITracer; not cloud Observe'}
(root/'qa'/'trace-live-result.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
