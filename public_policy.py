"""Bounded public resource controls. No IP/device data or secrets are retained."""
import os,sqlite3,time,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PUBLIC=os.getenv('MEND_PUBLIC_MODE')=='yes'
LIMIT=24
def reserve():
    if not PUBLIC:return True
    today=time.strftime('%Y-%m-%d',time.gmtime())
    with sqlite3.connect(ROOT/'run-quota.sqlite',timeout=10) as db:
        db.execute('CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY,n INTEGER,last REAL)')
        db.execute('BEGIN IMMEDIATE')
        r=db.execute('SELECT n,last FROM usage WHERE day=?',(today,)).fetchone()
        now=time.time()
        if r and (r[0]>=LIMIT or now-r[1]<10):return False
        db.execute('INSERT INTO usage(day,n,last) VALUES(?,1,?) ON CONFLICT(day) DO UPDATE SET n=n+1,last=excluded.last',(today,now))
        db.execute('DELETE FROM usage WHERE day<?',(today,))
    return True
def validate_case(release,value):
    if value is None:return None
    if release!='M01' or not isinstance(value,dict) or set(value)!={'stock','quantity','repeat'}:raise ValueError('Unsupported custom case')
    if type(value['stock']) is not int or not 0<=value['stock']<=100000 or type(value['quantity']) is not int or not -100000<=value['quantity']<=100000 or type(value['repeat']) is not bool:raise ValueError('Invalid custom case')
    return value
def case_and_expected(value):
    case={'id':'T99','split':'additional','stock':value['stock'],'quantity':value['quantity'],'order':'CUSTOM-99','repeat':value['repeat']}
    ok=0<case['quantity']<=case['stock']
    expected={'reported':'CONFIRMED' if ok else 'REJECTED','receipt':'RES-CUSTOM-99' if ok else None,'remaining':case['stock']-case['quantity'] if ok else case['stock'],'reservations':int(ok),'wire_schema':True,'schema_lookup':True,'calls':2 if case['repeat'] else 1}
    return case,expected
