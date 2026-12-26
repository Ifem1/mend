from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import uuid,threading,time,json,asyncio,zipfile,os,re,traceback
import provider
import public_policy as policy
from tracing import run_trace
from engine import mend,write,RELEASES,ROOT
from mcp_engine import run_mcp
RELEASES["M01"]={"id":"M01","note":"Real MCP Python SDK 1.x → 2.x. Old Python attributes no longer read error flags, structured receipts and schemas correctly; wire keys remain camelCase.","family":"mcp"}
RUNS=ROOT/'runs';RUNS.mkdir(exist_ok=True); PUBLIC=ROOT/'public';lock=threading.RLock();jobs={};requests={};busy=threading.Lock()
def save(job):write(RUNS/job['id']/'status.json',job)
def discard_patch(folder):
    for name in ('verified-consumer.patch','verified-adapter.json'):
        (folder/name).unlink(missing_ok=True)
def worker(job):
    folder=RUNS/job['id']
    def emit(kind,data):
        with lock:
            job['events'].append({'kind':kind,'data':data,'timestamp':time.time()});save(job)
    try:
        with run_trace(folder,job['release']) as root_span:
            result=asyncio.run(run_mcp(folder,emit,job['evaluate'],job.get('custom')) if job['release']=='M01' else mend(folder,job['release'],emit,job['evaluate']))
            root_span.set_attribute('mend.decision',result['decision'])
        trace=json.loads((folder/'future-agi-trace.json').read_text());result['trace_spans']=len(trace['spans'])
        with lock:job.update(status='complete',result=result);save(job)
    except Exception as exc:
        discard_patch(folder)
        safe_prefixes=('Free inference','Server inference configuration','Free model catalog','Daily public demo inference','Hosted model could not','Hosted model request rejected (HTTP ','Hosted model network connection failed or timed out','Invalid hosted model','No valid hosted','Unexpected model identity','Unexpected nonzero inference cost','Future AGI evaluation disabled')
        message=str(exc)[:300]
        reason=message if not policy.PUBLIC or message.startswith(safe_prefixes) else 'Verification could not complete. No recommendation issued.'
        with lock:job.update(status='error',result={'decision':'HOLD','reason':reason});save(job)
        if not policy.PUBLIC:traceback.print_exc()
    finally:busy.release()
class Handler(BaseHTTPRequestHandler):
    timeout=15
    def send(self,code,body,typ='application/json'):
        if not isinstance(body,bytes):body=json.dumps(body).encode()
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(body)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/recorded-evidence/mcp':
            return self.send(200,(ROOT/'evidence'/'hosted-mcp-20261226.zip').read_bytes(),'application/zip')
        if path=='/api/recorded-evidence/hold':
            return self.send(200,(ROOT/'evidence'/'hosted-hold-20261226.zip').read_bytes(),'application/zip')
        if path=='/api/developer-kit':
            import io
            buff=io.BytesIO()
            with zipfile.ZipFile(buff,'w',zipfile.ZIP_DEFLATED) as z:
                for rel in ('SDK.md','LICENSE','requirements.txt','package.json','package-lock.json','qwen3.sha256','portable_runner.py','portable_adapter.py','portable_propose.mjs','verify_portable.py'):
                    z.write(ROOT/rel,rel)
                z.write(ROOT/'KIT_README.md','README.md')
                for f in (ROOT/'examples'/'invoice-contract').glob('*'):
                    if f.is_file():z.write(f,str(f.relative_to(ROOT)))
            return self.send(200,buff.getvalue(),'application/zip')
        if path=='/api/releases':return self.send(200,list(RELEASES.values()))
        if path=='/api/runs':
            with lock:return self.send(200,[{k:v for k,v in j.items() if k not in ('events','request_id')} for j in sorted(jobs.values(),key=lambda x:x['created'],reverse=True)])
        if path=='/api/health':return self.send(200,{'service':'Mend','mode':'hosted disposable sandbox' if policy.PUBLIC else 'local sandbox','proposer':{'workers-ai':'Workers AI','openrouter-free':'OpenRouter free model'}.get(os.getenv('MEND_PROVIDER'),'local model'),'evaluate':'Future AGI ALK 0.3.8'})
        request_match=re.fullmatch(r'/api/request/([a-f0-9]{32})',path)
        if request_match:
            with lock:rid=requests.get(request_match.group(1))
            return self.send(200,{'id':rid}) if rid else self.send(404,{'error':'Request not recorded on this instance.'})
        match=re.fullmatch(r'/api/run/([a-f0-9]{32})(/evidence)?',path)
        if match:
            rid=match.group(1)
            with lock:j=jobs.get(rid)
            if not j:return self.send(404,{'error':'Run not found'})
            if match.group(2):
                if j['status']=='running':return self.send(409,{'error':'Run still active'})
                from evidence_export import evidence_zip
                with lock:return self.send(200,evidence_zip(RUNS/rid,j),'application/zip')
            with lock:return self.send(200,{k:v for k,v in j.items() if k!='request_id'})
        files={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/mend.svg':('mend.svg','image/svg+xml'),'/repair-loop.svg':('repair-loop.svg','image/svg+xml'),'/sculpture.js':('sculpture.js','text/javascript; charset=utf-8'),'/vendor/three.module.min.js':('vendor/three.module.min.js','text/javascript; charset=utf-8'),'/vendor/three.core.min.js':('vendor/three.core.min.js','text/javascript; charset=utf-8')}
        if path in files:
            f,t=files[path];return self.send(200,(PUBLIC/f).read_bytes(),t)
        return self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.path!='/api/run':return self.send(404,{'error':'Not found'})
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':return self.send(415,{'error':'JSON required'})
        origin=self.headers.get('Origin')
        if origin and origin not in ('http://127.0.0.1:8765','http://localhost:8765',os.getenv('MEND_PUBLIC_ORIGIN') or os.getenv('RENDER_EXTERNAL_URL','')):return self.send(403,{'error':'Cross-origin execution denied'})
        try:
            n=int(self.headers.get('Content-Length','0'));assert 0<n<=500
            data=json.loads(self.rfile.read(n));release=data.get('release');enabled=data.get('evaluate',True)
            if not isinstance(data,dict) or set(data)-{'release','evaluate','request_id','custom'} or release not in RELEASES or type(enabled) is not bool:raise ValueError()
            custom=policy.validate_case(release,data.get('custom'));request_id=data.get('request_id')
            if request_id is not None and (not isinstance(request_id,str) or not re.fullmatch('[a-f0-9]{32}',request_id)):raise ValueError()
        except Exception:return self.send(400,{'error':'Choose a supported sandbox release'})
        with lock:
            if request_id in requests:
                old=jobs[requests[request_id]]
                if (release,enabled,custom)!=(old['release'],old['evaluate'],old.get('custom')):return self.send(409,{'error':'Request identity already used with different inputs'})
                return self.send(202,{'id':old['id'],'reused':True})
            if not busy.acquire(blocking=False):return self.send(409,{'error':'A verification is already running. Wait for it to finish.'})
            try:
                if not policy.reserve():
                    busy.release();return self.send(429,{'error':'Public run limit reached. Inspect existing evidence or try again later.'})
                rid=uuid.uuid4().hex;job={'id':rid,'release':release,'status':'running','created':time.time(),'evaluate':enabled,'events':[],'result':None,'custom':custom,'request_id':request_id,'origin':'live','environment':'hosted disposable sandbox' if policy.PUBLIC else 'local sandbox'}
                (RUNS/rid).mkdir();save(job);jobs[rid]=job
                if request_id:requests[request_id]=rid
            except Exception:
                busy.release();return self.send(503,{'error':'Could not persist run. No operation started.'})
        threading.Thread(target=worker,args=(job,),daemon=True).start();self.send(202,{'id':rid})
    def log_message(self,*args):pass
if __name__=='__main__':
    for p in RUNS.glob('*/status.json'):
        try:
            j=json.loads(p.read_text())
            if j['status']=='running':
                discard_patch(p.parent);j.update(status='error',result={'decision':'HOLD','reason':'Process interrupted. No recommendation issued.'});save(j)
            j['origin']='recorded';j.setdefault('environment','local sandbox');jobs[j['id']]=j
            if j.get('request_id'):requests[j['request_id']]=j['id']
        except Exception:pass
    threading.Thread(target=ThreadingHTTPServer(('127.0.0.1',18740),provider.Handler).serve_forever,daemon=True).start()
    if policy.PUBLIC and not (os.getenv('MEND_PUBLIC_ORIGIN') or os.getenv('RENDER_EXTERNAL_URL')):raise RuntimeError('Public origin must be configured')
    print('Mend server running on 127.0.0.1:8765',flush=True)
    ThreadingHTTPServer((os.getenv('MEND_BIND','127.0.0.1'),int(os.getenv('PORT','8765'))),Handler).serve_forever()
