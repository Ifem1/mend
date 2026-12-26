import json,urllib.request,urllib.error,time,zipfile,io
base='http://127.0.0.1:8765'
def call(path,body=None,origin=None):
 req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json',**({'Origin':origin} if origin else {})})
 try:
  with urllib.request.urlopen(req,timeout=20) as r:return r.status,r.read(),dict(r.headers)
 except urllib.error.HTTPError as e:return e.code,e.read(),dict(e.headers)
def job(rid):
 for _ in range(100):
  _,raw,_=call('/api/run/'+rid);j=json.loads(raw)
  if j['status']!='running':return j
  time.sleep(.2)
 raise RuntimeError('job timeout')
status,raw,headers=call('/api/health');h=json.loads(raw);assert h['mode']=='hosted disposable sandbox' and h['proposer']=='OpenRouter free model';assert headers['X-Frame-Options']=='DENY' and 'camera=()' in headers['Permissions-Policy']
assert call('/api/run',{'release':'M01'},'https://incorrect.example')[0]==403
status,raw,_=call('/api/run',{'release':'M01','request_id':'0123456789abcdef0123456789abcdef'},'https://mend-test.example');assert status==202
rid=json.loads(raw)['id'];j=job(rid);assert j['result']['decision']=='HOLD' and 'Free inference access has not been verified' in j['result']['reason'];assert not j.get('request_id')
status,raw,_=call('/api/run/'+rid+'/evidence');assert status==200 and 'verified-consumer.patch' not in zipfile.ZipFile(io.BytesIO(raw)).namelist()
# cooldown should block a separate fresh public request; same identity is permitted.
assert call('/api/run',{'release':'M01','request_id':'0123456789abcdef0123456789abcdef'},'https://mend-test.example')[0]==202
assert call('/api/run',{'release':'R00'},'https://mend-test.example')[0]==429
status,raw,_=call('/api/developer-kit');files=zipfile.ZipFile(io.BytesIO(raw)).namelist();assert 'examples/invoice-contract/candidate.py' in files and 'portable_runner.py' in files and 'README.md' in files and not any('sqlite' in x or '.gguf' in x for x in files)
print('PASS: public-mode actual local server, missing free confirmation holds, cross origin blocked, cooldown enforced, same request reconciled, no patch on HOLD, security headers, developer-kit download. Not hosted or live model verification.')
