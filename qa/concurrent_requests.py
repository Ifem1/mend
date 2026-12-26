"""Bounded concurrent start test. R00 uses unchanged authored control; no model calls."""
import concurrent.futures,threading,urllib.request,urllib.error,time,uuid,json,pathlib,sys
base=sys.argv[1];dest=pathlib.Path(sys.argv[2]);barrier=threading.Barrier(5);same=uuid.uuid4().hex; ids=[same,same,same,uuid.uuid4().hex,uuid.uuid4().hex]
def one(item):
 n,reqid=item;payload={'release':'R00','request_id':reqid};barrier.wait();started=time.monotonic(); req=urllib.request.Request(base+'/api/run',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Origin':base})
 try:
  with urllib.request.urlopen(req,timeout=30) as r:status=r.status;body=json.load(r)
 except urllib.error.HTTPError as r:status=r.code;body=json.load(r)
 except Exception as e:status=0;body={'error':type(e).__name__}
 return {'client':n,'request_id':reqid,'started':started,'finished':time.monotonic(),'status':status,'body':body}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e: results=list(e.map(one,enumerate(ids)))
accepted={r['body'].get('id') for r in results if r['status']==202};assert None not in accepted;summary={'base':base,'clients':len(results),'unique_accepted_jobs':len(accepted),'accepted_responses':sum(r['status']==202 for r in results),'blocked_responses':sum(r['status'] in (409,429) for r in results),'transport_failures':sum(r['status']==0 for r in results),'results':results};dest.write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));assert len(accepted)==1 and not summary['transport_failures'] and all(r['status'] in (202,409,429) for r in results)
