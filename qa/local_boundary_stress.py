"""Actual MCP SDK v2 and isolated SQLite property cases. No remote model calls."""
import asyncio,importlib.util,json,os,pathlib,sqlite3,sys,time,itertools
project=pathlib.Path(os.getenv('MEND_STRESS_PROJECT','.')).resolve();sys.path.insert(0,str(project))
from mcp_engine import candidate
from mcp_migration.mcp_fixture import run
from public_policy import case_and_expected
out=pathlib.Path(os.getenv('MEND_TEST_OUTPUT','qa/stress-output'));out.mkdir(parents=True,exist_ok=True); db=out/'boundary-ledger.sqlite'; db.unlink(missing_ok=True)
# Fixed boundary matrix: include both successful/rejected claims, exact stock, zero, invalid negative and maximum.
inputs=[]
for stock in (0,1,17,99999,100000):
 for qty in sorted(set((-100000,-1,0,1,stock,max(0,stock-1),min(100000,stock+1),100000))):
  for repeat in (False,True):inputs.append((stock,qty,repeat))
async def main():
 started=time.monotonic();sem=asyncio.Semaphore(4); rows=[]
 async def verify(index,values):
  stock,quantity,repeat=values; case,want=case_and_expected({'stock':stock,'quantity':quantity,'repeat':repeat});case['order']=f'STRESS-{index:04d}';ok=0<quantity<=stock;want['receipt']='RES-'+case['order'] if ok else None
  for mapping in ('1111','0000'):
   path=out/f'consumer-{mapping}.py';path.write_text(candidate(mapping))
   async with sem: result=await run(case,path,db)
   with sqlite3.connect(db) as c:
    rec=c.execute('SELECT initial,remaining FROM trial WHERE id=?',(result['trial'],)).fetchone();reservations=c.execute('SELECT order_id,units FROM reservations WHERE trial=?',(result['trial'],)).fetchall();actions=c.execute('SELECT ordinal,accepted FROM actions WHERE trial=? ORDER BY ordinal',(result['trial'],)).fetchall()
   expect_res=[(case['order'],quantity)] if ok else [];expect_count=2 if repeat else 1
   ledger=rec==(stock, stock-quantity if ok else stock) and rec[1]>=0 and reservations==expect_res and len(actions)==expect_count and all(accepted==int(ok) for _,accepted in actions)
   rows.append({'stock':stock,'quantity':quantity,'repeat':repeat,'mapping':mapping,'passed':result['actual']==want and ledger,'ledger_pass':ledger,'actual':result['actual'],'expected':want,'trial':result['trial'],'calls':len(actions)})
 for i in range(0,len(inputs),4):
  await asyncio.gather(*(verify(n,inputs[n]) for n in range(i,min(i+4,len(inputs)))))
  if i%20==0:print('Completed case pairs',min(i+4,len(inputs)), '/',len(inputs),flush=True)
 summary={'scope':'local actual MCP 2.4.1 clients and SQLite, fixed verified repair vs unchanged consumer; no model or optimizer ran for this property matrix','distinct_cases':len(inputs),'total_case_executions':len(rows),'tool_calls':sum(r['calls'] for r in rows),'fixed_pass':sum(r['passed'] for r in rows if r['mapping']=='1111'),'unchanged_pass':sum(r['passed'] for r in rows if r['mapping']=='0000'),'ledger_errors':sum(not r['ledger_pass'] for r in rows),'seconds':round(time.monotonic()-started,3)}
 (out/'boundary-results.json').write_text(json.dumps({'summary':summary,'rows':rows},indent=2));print(json.dumps(summary,indent=2));assert summary['fixed_pass']==len(inputs) and summary['ledger_errors']==0
asyncio.run(main())
