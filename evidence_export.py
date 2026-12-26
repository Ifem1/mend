"""Self-contained, bounded, per-run evidence snapshots and offline verifier."""
import json,sqlite3,io,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def snapshot_http(folder,job):
    ids=list(dict.fromkeys(r['trial'] for e in job['events'] if e['kind']=='candidate' for r in e['data']['results']))
    if not ids:return
    dest=folder/'http-ledger.sqlite'
    with sqlite3.connect(ROOT/'sandbox.sqlite') as src,sqlite3.connect(dest) as db:
        db.executescript('CREATE TABLE IF NOT EXISTS trials (id TEXT PRIMARY KEY, release TEXT, scenario TEXT, inventory INTEGER);CREATE TABLE IF NOT EXISTS dispatches (trial TEXT, op TEXT, merchant_order TEXT, qty INTEGER, destination TEXT, status TEXT, reads INTEGER, PRIMARY KEY(trial, op));CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, trial TEXT, endpoint TEXT, payload TEXT, response TEXT);')
        for tid in ids:
            for table,field,argc in [('trials','id',4),('dispatches','trial',7),('events','trial',5)]:
                data=src.execute(f'SELECT * FROM {table} WHERE {field}=?',(tid,)).fetchall()
                db.executemany(f'INSERT OR IGNORE INTO {table} VALUES('+','.join('?' for _ in range(argc))+')',data)
def evidence_zip(folder,job):
    if job['release']!='M01':snapshot_http(folder,job)
    buff=io.BytesIO()
    with zipfile.ZipFile(buff,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(folder.glob('*')):
            if p.is_file() and p.name!='status.json' and not p.name.endswith('.tmp') and ((job.get('result') or {}).get('decision')=='VERIFIED' or p.name not in ('verified-consumer.patch','verified-adapter.json')):z.write(p,p.name)
        z.writestr('status.json',json.dumps({k:v for k,v in job.items() if k!='request_id'},indent=2))
        z.write(ROOT/'verify_bundle.py','verify_bundle.py')
    return buff.getvalue()
