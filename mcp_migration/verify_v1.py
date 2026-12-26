import json,sqlite3
from pathlib import Path
p=Path(__file__).resolve().parent;gold=json.loads((p/'expected.json').read_text());rows=json.loads((p/'v1-baseline.json').read_text())
with sqlite3.connect(p/'v1-ledger.sqlite') as db:
 for r in rows:
  t=r['trial'];s=db.execute('select remaining from trial where id=?',(t,)).fetchone()[0];n=db.execute('select count(*) from reservations where trial=?',(t,)).fetchone()[0];c=db.execute('select count(*) from actions where trial=?',(t,)).fetchone()[0];assert r['actual']==gold[r['case']];assert [s,n,c]==[r['actual']['remaining'],r['actual']['reservations'],r['actual']['calls']]
print('v1 independent',len(rows),'operations verified')
