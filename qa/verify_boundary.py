"""Run with standard Python from extracted local property-test bundle."""
import sqlite3,json,pathlib
p=pathlib.Path(__file__).resolve().parent;data=json.loads((p/'boundary-results.json').read_text());rows=data['rows'];errors=[];fixed=old=ops=0
with sqlite3.connect(p/'boundary-ledger.sqlite') as db:
 for r in rows:
  i=r['trial'];q=r['quantity'];stock=r['stock'];ok=0<q<=stock;calls=2 if r['repeat'] else 1;expected_remaining=stock-q if ok else stock
  state=db.execute('select initial,remaining from trial where id=?',(i,)).fetchone();res=db.execute('select order_id,units from reservations where trial=?',(i,)).fetchall();actions=db.execute('select ordinal,accepted from actions where trial=? order by ordinal',(i,)).fetchall();ops+=len(actions)
  ledger=state==(stock,expected_remaining) and (len(res)==1 and res[0][1]==q if ok else not res) and len(actions)==calls and all(a[1]==int(ok) for a in actions)
  want={'reported':'CONFIRMED' if ok else 'REJECTED','receipt':'RES-'+res[0][0] if ok and res else None,'remaining':expected_remaining,'reservations':int(ok),'wire_schema':True,'schema_lookup':True,'calls':calls}
  valid=ledger and r['actual']==want
  if not ledger or valid!=r['passed']:errors.append(i)
  if r['mapping']=='1111':fixed+=valid
  elif r['mapping']=='0000':old+=valid
  else:errors.append(i)
 if db.execute('select count(*) from trial').fetchone()[0]!=len(rows):errors.append('unexpected trial count')
summary={'cases':len(rows)//2,'executions':len(rows),'tool_calls':ops,'fixed_pass':fixed,'unchanged_pass':old,'errors':errors};print(json.dumps(summary,indent=2));assert not errors and fixed==len(rows)//2
