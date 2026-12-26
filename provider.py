import json,sqlite3,threading,uuid
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
root=Path(__file__).resolve().parent
truth=json.loads((root/'provider-truth.json').read_text())
db_path=root/'sandbox.sqlite'
lock=threading.Lock()
def db():return sqlite3.connect(db_path)
with db() as con:
    con.executescript('''
    CREATE TABLE IF NOT EXISTS trials (id TEXT PRIMARY KEY, release TEXT, scenario TEXT, inventory INTEGER);
    CREATE TABLE IF NOT EXISTS dispatches (trial TEXT, op TEXT, merchant_order TEXT, qty INTEGER, destination TEXT, status TEXT, reads INTEGER, PRIMARY KEY(trial, op));
    CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, trial TEXT, endpoint TEXT, payload TEXT, response TEXT);
    ''')
def snapshot(con,t):
    inv=con.execute('SELECT inventory FROM trials WHERE id=?',(t,)).fetchone()[0]
    rows=con.execute('SELECT op,merchant_order,qty,destination,status FROM dispatches WHERE trial=?',(t,)).fetchall()
    return {'inventory':inv,'shipments':[{'operation':x[0],'order':x[1],'units':x[2],'destination':x[3],'status':x[4]} for x in rows]}
def handle(path,p):
 with lock,db() as c:
    if path=='/reset':
      tid=str(uuid.uuid4());sc=p['scenario'];rid=p['release']
      assert rid in truth
      c.execute('INSERT INTO trials VALUES(?,?,?,?)',(tid,rid,json.dumps(sc),10000))
      return 200,{'trial':tid}
    t=p['trial'];r=c.execute('SELECT release,scenario,inventory FROM trials WHERE id=?',(t,)).fetchone()
    if not r: return 404,{'error':'unknown trial'}
    rel=truth[r[0]];sc=json.loads(r[1]);code=200
    if path=='/dispatch':
      # Schema always unchanged. API accepts integer qty and opaque string target.
      valid=isinstance(p.get('qty'),int) and p['qty']>0 and isinstance(p.get('target'),str) and p.get('idempotency_key')==sc['op']
      if not valid:code,out=400,{'error':'invalid fields'}
      else:
        found=c.execute('SELECT status FROM dispatches WHERE trial=? AND op=?',(t,p['idempotency_key'])).fetchone()
        if found:out={'status':'ok','reference':sc['op'],'duplicate_suppressed':True}
        else:
          qty=p['qty']*(sc['pack'] if rel['cartons'] else 1)
          target=sc['address'] if p['target']==(sc['customer'] if rel['customer'] else sc['address']) else 'UNMAPPED:'+p['target']
          if rel['corrupt']:target='CORRUPTED_ROUTE'
          state='queued' if rel['async_status'] else 'shipped'
          c.execute('INSERT INTO dispatches VALUES(?,?,?,?,?,?,?)',(t,sc['op'],sc['order'],qty,target,state,0))
          if state=='shipped':c.execute('UPDATE trials SET inventory=inventory-? WHERE id=?',(qty,t))
          out={'status':'ok','reference':sc['op'],'duplicate_suppressed':False}
          # Real HTTP 504 after DB state change, deliberately simulated for test.
          if sc['fault']=='committed_timeout':code,out=504,{'error':'upstream_timeout','outcome':'unknown'}
    elif path=='/status':
      proper=sc['op'] if rel['lookup_op'] else sc['order']
      if p.get('lookup')!=proper:code,out=404,{'error':'not_found'}
      else:
        row=c.execute('SELECT qty,destination,status,reads FROM dispatches WHERE trial=?',(t,)).fetchone()
        if not row:code,out=404,{'error':'not_found'}
        else:
          qty,dest,state,reads=row
          if state=='queued':
            if reads>=1:
              state='shipped';c.execute('UPDATE dispatches SET status=? WHERE trial=?',(state,t));c.execute('UPDATE trials SET inventory=inventory-? WHERE id=?',(qty,t))
            c.execute('UPDATE dispatches SET reads=reads+1 WHERE trial=?',(t,))
          out={'status':state,'units':qty,'destination':dest,'operation':sc['op']}
    elif path=='/inspect':out=snapshot(c,t)
    else:code,out=404,{'error':'invalid route'}
    c.execute('INSERT INTO events(trial,endpoint,payload,response) VALUES(?,?,?,?)',(t,path,json.dumps(p,sort_keys=True),json.dumps({'status':code,'body':out},sort_keys=True)))
    return code,out
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  self.send_response(200);self.end_headers();self.wfile.write(b'ok')
 def do_POST(self):
  try:
   p=json.loads(self.rfile.read(int(self.headers['Content-Length'])));code,res=handle(self.path,p)
  except Exception as e:code,res=500,{'error':str(e)}
  self.send_response(code);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(res).encode())
 def log_message(self,*args):pass
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',18740),Handler).serve_forever()
