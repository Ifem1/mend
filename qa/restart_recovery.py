"""Local real process interruption immediately after an accepted request."""
import subprocess,sys,os,json,pathlib,time,uuid,urllib.request,urllib.error
out=pathlib.Path(os.getenv('MEND_TEST_OUTPUT','qa/stress-output')).resolve();out.mkdir(parents=True,exist_ok=True);project=pathlib.Path(os.environ['MEND_STRESS_PROJECT']); port='18741';base='http://127.0.0.1:'+port;env={**os.environ,'PORT':port,'MEND_PUBLIC_MODE':'yes','MEND_BIND':'127.0.0.1','MEND_PUBLIC_ORIGIN':base,'MEND_PROVIDER':'workers-ai','MEND_WORKERS_AI_FREE_CONFIRMED':'no','AGENT_LEARNING_SYNC':'local','LITELLM_LOCAL_MODEL_COST_MAP':'True','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
def get(path,data=None):
 req=urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json','Origin':base})
 with urllib.request.urlopen(req,timeout=3) as r:return r.status,json.load(r)
def launch(log):
 proc=subprocess.Popen([sys.executable,'server.py'],cwd=project,env=env,stdout=log,stderr=log)
 for i in range(100):
  if proc.poll() is not None:raise RuntimeError('Server exited')
  try:
   if get('/api/health')[0]==200:return proc
  except Exception:pass
  time.sleep(.1)
 raise RuntimeError('Server did not start')
with open(out/'restart-server.log','w') as l:
 proc=launch(l)
 try:
  reqid=uuid.uuid4().hex;status,r=get('/api/run',{'release':'M01','request_id':reqid});assert status==202;rid=r['id'];proc.kill();proc.wait(timeout=5);p=project/'runs'/rid/'status.json';before=json.loads(p.read_text());print('Before restart',before['status'],rid);assert before['status']=='running','Actual process did not interrupt a running job'
  proc=launch(l);_,after=get('/api/run/'+rid);assert after['status']=='error' and after['result']['decision']=='HOLD';assert 'interrupted' in after['result']['reason'].lower();assert not (p.parent/'verified-consumer.patch').exists();_,found=get('/api/request/'+reqid);assert found['id']==rid;replay_status,replay=get('/api/run',{'release':'M01','request_id':reqid});assert replay_status==202 and replay=={'id':rid,'reused':True};result={'scope':'actual local process crash and restart, no hosted instance interrupted','id':rid,'prior':before['status'],'after':after['status'],'decision':after['result'],'same_request_reused':True,'patch_present':False};(out/'restart.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 finally:
  if proc.poll() is None:proc.terminate();proc.wait(timeout=10)
