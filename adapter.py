"""Future AGI simulation adapter; uses genuine local HTTP calls, not direct provider truth."""
import json,urllib.request,urllib.error,re
from pathlib import Path
root=Path(__file__).resolve().parent
cases={r['id']:r for r in json.loads((root/'cases.json').read_text())}
def call(path,p):
 req=urllib.request.Request('http://127.0.0.1:18740'+path,data=json.dumps(p).encode(),headers={'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=10) as response:return response.status,json.load(response)
 except urllib.error.HTTPError as e:return e.code,json.load(e)
def workflow(turn):
 # ALK wraps the situation in a persona message; only the task marker is read.
 text=turn.new_message['content'];m=re.search(r'MEND_TASK:([A-Z0-9]+):([A-Z0-9]+):([01]{4})',text)
 if not m:raise ValueError('missing task marker')
 rid,cid,bits=m.groups();sc=cases[cid]
 reset_code,reset=call('/reset',{'release':rid,'scenario':sc})
 assert reset_code==200
 t=reset['trial'];qty=sc['quantity']//sc['pack'] if bits[0]=='1' else sc['quantity'];target=sc['customer'] if bits[1]=='1' else sc['address']
 request={'trial':t,'qty':qty,'target':target,'idempotency_key':sc['op']}
 code,reply=call('/dispatch',request);trace=[{'action':'dispatch','http':code,'reply':reply}]
 reported='HOLD'
 if code==200 and bits[2]=='0':reported='DONE'
 elif code in (200,504):
  key=sc['op'] if bits[3]=='1' else sc['order']
  # Reconcile ambiguity with readback, never blindly resubmit.
  for _ in range(3):
   s,r=call('/status',{'trial':t,'lookup':key});trace.append({'action':'status','http':s,'reply':r})
   if s==200 and r.get('status')=='shipped':reported='DONE';break
   if s!=200:break
 if sc['fault']=='repeat_request':
  # Same operation delivered twice by upstream; provider stable idempotency. Never retry unknown.
  if reported=='DONE':
   s,r=call('/dispatch',request);trace.append({'action':'repeat','http':s,'reply':r})
 # Independent re-read is part of harness evidence; no advancement of queued tasks here.
 s,actual=call('/inspect',{'trial':t});assert s==200
 return json.dumps({'trial':t,'reported':reported,'trace':trace,'actual':actual},sort_keys=True)
