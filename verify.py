"""Check actual stored decisions independently using ordinary SQL assertion logic."""
import json,sqlite3,sys
from pathlib import Path
p=Path(__file__).resolve().parent
n=0;errors=[];summary=[]
for file in sorted((p/'runs').glob('*/status.json')):
 job=json.loads(file.read_text());candidates=[];held=[];mcp=job['release']=='M01';dbfile=file.parent/'mcp-ledger.sqlite' if mcp else p/'sandbox.sqlite'
 for event in job['events']:
  if event['kind']!='candidate':continue
  d=event['data'];candidates.append(d)
  for row in d['results']:
   try:
    t=row['trial']
    with sqlite3.connect(dbfile) as db:
     if mcp:
      remaining=db.execute('select remaining from trial where id=?',(t,)).fetchone()[0];reservations=db.execute('select order_id,units from reservations where trial=?',(t,)).fetchall();actions=db.execute('select ordinal,accepted from actions where trial=? order by ordinal',(t,)).fetchall();got={**row['actual'],'remaining':remaining,'reservations':len(reservations),'calls':len(actions)}
      if [list(r) for r in reservations]!=row['state']['reservations'] or [list(r) for r in actions]!=row['state']['actions']:errors.append(t)
     else:
      inv=db.execute('select inventory from trials where id=?',(t,)).fetchone();ships=db.execute('select qty,destination,status from dispatches where trial=?',(t,)).fetchall();got={'rows':len(ships),'units':sum(s[0] for s in ships),'destination':ships[0][1] if len(ships)==1 else None,'status':ships[0][2] if len(ships)==1 else None,'inventory':inv[0] if inv else None,'reported':row['actual']['reported']}
    if got!=row['actual'] or ((got==row['expected'])!=row['pass']):errors.append(t)
    n+=1
    if d['stage']=='heldout':held.append(row['pass'])
   except Exception as exc:errors.append(f'{file.parent.name}:{row.get("trial")}:{type(exc).__name__}')
 decision=(job.get('result') or {}).get('decision'); patch=file.parent/('verified-consumer.patch' if mcp else 'verified-adapter.json')
 if decision=='VERIFIED' and (len(held)!=(8 if mcp else 3) or not all(held) or not patch.is_file()):errors.append(job['id'])
 if decision=='HOLD' and patch.exists():errors.append(job['id'])
 summary.append({'run':job['id'],'release':job['release'],'status':job['status'],'decision':decision,'attempts':len(candidates),'ledger_checks':sum(len(d['results']) for d in candidates)})
print(json.dumps({'ledger_checks':n,'errors':errors,'runs':summary},indent=2));sys.exit(bool(errors))
