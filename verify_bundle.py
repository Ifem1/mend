"""Run with standard Python from an extracted Mend evidence ZIP."""
import json,sqlite3,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
job=json.loads((root/'status.json').read_text())
mcp=job['release']=='M01'
rows=[(e['data'],r) for e in job['events'] if e['kind']=='candidate' for r in e['data']['results']]
errors=[];held=[];extra=[]
if mcp and (root/'sealed.sha256').exists():
    for line in (root/'sealed.sha256').read_text().splitlines():
        digest,name=line.split();p=root/('frozen-'+name if job.get('custom') else name)
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:errors.append('frozen fixture checksum: '+name)
if rows:
    with sqlite3.connect(root/('mcp-ledger.sqlite' if mcp else 'http-ledger.sqlite')) as db:
      for d,r in rows:
        t=r['trial'];a=r['actual']
        try:
          if mcp:
            remaining=db.execute('select remaining from trial where id=?',(t,)).fetchone()[0]
            state=db.execute('select order_id,units from reservations where trial=?',(t,)).fetchall()
            actions=db.execute('select ordinal,accepted from actions where trial=? order by ordinal',(t,)).fetchall()
            actual={**a,'remaining':remaining,'reservations':len(state),'calls':len(actions)}
            consistent=[list(x) for x in state]==r['state']['reservations'] and [list(x) for x in actions]==r['state']['actions']
          else:
            inventory=db.execute('select inventory from trials where id=?',(t,)).fetchone()[0]
            state=db.execute('select qty,destination,status from dispatches where trial=?',(t,)).fetchall()
            actual={'rows':len(state),'units':sum(x[0] for x in state),'destination':state[0][1] if len(state)==1 else None,'status':state[0][2] if len(state)==1 else None,'inventory':inventory,'reported':a['reported']}
            consistent=True
          if actual!=a or not consistent or (actual==r['expected'])!=r['pass'] or r['sdk']['passed']!=(actual==r['expected']):errors.append(t)
          if d['stage']=='heldout':held.append(r['pass'])
          if d['stage']=='additional-user-case':extra.append(r['pass'])
        except Exception as e:errors.append(t+':'+type(e).__name__)
decision=(job.get('result') or {}).get('decision')
patch=root/('verified-consumer.patch' if mcp else 'verified-adapter.json')
if decision=='VERIFIED' and (len(held)!=(8 if mcp else 3) or not all(held) or not patch.is_file() or (job.get('custom') is not None and extra!=[True])):errors.append('invalid promotion')
if decision=='HOLD' and patch.exists():errors.append('patch exists for held run')
print(json.dumps({'decision':decision,'operations':len(rows),'heldout_passed':sum(held),'heldout_total':len(held),'additional_passed':sum(extra),'additional_total':len(extra),'errors':errors},indent=2))
sys.exit(bool(errors))
