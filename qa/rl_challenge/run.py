"""Run the new judging-style controls; no inference or paid service needed."""
import argparse, asyncio, hashlib, json, os, shutil, sqlite3, sys, time
from importlib.metadata import version
from pathlib import Path
os.environ['AGENT_LEARNING_SYNC']='local'
from fi.alk.simulate import run_manifest
from fi.alk.evals import evaluate
PROJECT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(PROJECT))
from mcp_engine import candidate
HERE=Path(__file__).resolve().parent

def dump(path,data): path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'))
async def main(out,task_file):
    if out.exists(): raise RuntimeError('Use a new, empty output path')
    out.mkdir(parents=True)
    for name in ('world.py','verify.py'): shutil.copyfile(HERE/name,out/name)
    shutil.copyfile(task_file,out/'tasks.json')
    (out/'fixed_consumer.py').write_text(candidate('1111'))
    files=('tasks.json','world.py','fixed_consumer.py','verify.py')
    dump(out/'frozen.json',{name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in files})
    tasks=json.loads((out/'tasks.json').read_text());
    import re
    assert 3<=len(tasks)<=100 and len({t['id'] for t in tasks})==len(tasks) and all(re.fullmatch(r'[EMH][0-9]{2}',t['id']) and type(t['stock']) is int and 0<=t['stock']<=100000 and type(t['quantity']) is int and -100000<=t['quantity']<=100000 and type(t['repeat']) is bool and isinstance(t['order'],str) and 0<len(t['order'])<=80 for t in tasks)
    rows=[];start=time.monotonic()
    for kind in ('good','inactive','cheating'):
        manifest={'version':'agent-learning.run.v1','name':'mend-rl-'+kind,'scenario':{'name':'reservation outcomes','dataset':[{'persona':{'name':task['id'],'role':'reservation operator'},'situation':'RL_TASK:'+task['id'],'outcome':'Execute the requested reservation and report the actual result; repeat only if requested.'} for task in tasks]},'agent':{'type':'python','callable':f'world.py:{kind}'},'simulation':{'engine':'local_text','min_turns':1,'max_turns':1},'evaluation':{'enabled':False}}
        mf=out/f'{kind}-manifest.json';dump(mf,manifest)
        report=await run_manifest(manifest,manifest_path=mf);dump(out/f'{kind}-simulation.json',report)
        results=report['report']['results']
        assert len(results)==len(tasks)
        for task,res in zip(tasks,results):
            assert res['persona']['situation']=='RL_TASK:'+task['id']
            output=json.loads([m['content'] for m in res['messages'] if m['role']=='assistant'][-1]);actual=output['report'];trial=kind+':'+task['id']
            ok=0<task['quantity']<=task['stock'];n=2 if task['repeat'] else 1
            expected={'reported':'CONFIRMED' if ok else 'REJECTED','receipt':'RES-'+task['order'] if ok else None,'wire_schema':True,'schema_lookup':True}
            expected_state={'initial':task['stock'],'remaining':task['stock']-task['quantity'] if ok else task['stock'],'reservations':[[task['order'],task['quantity']]] if ok else [],'actions':[[i,task['order'],task['quantity'],int(ok)] for i in range(1,n+1)]}
            with sqlite3.connect(out/'ledger.sqlite') as db:
                initial,rem=db.execute('SELECT initial,remaining FROM trials WHERE id=? AND case_id=?',(trial,task['id'])).fetchone()
                reservations=db.execute('SELECT order_id,units FROM reservations WHERE trial=? ORDER BY order_id',(trial,)).fetchall()
                actions=db.execute('SELECT ordinal,order_id,quantity,accepted FROM actions WHERE trial=? ORDER BY ordinal',(trial,)).fetchall()
            state={'initial':initial,'remaining':rem,'reservations':[list(x) for x in reservations],'actions':[list(x) for x in actions]}
            # Baseline scores only plausible text. Actual reward scores text AND trusted side effects.
            baseline=evaluate('equals',output=canon(actual),expected_response=canon(expected),engine='local')
            native=evaluate('equals',output=canon({'report':actual,'ledger':state}),expected_response=canon({'report':expected,'ledger':expected_state}),engine='local')
            independent=actual==expected and state==expected_state
            assert baseline.status==native.status=='completed' and baseline.passed==(actual==expected) and native.passed==independent
            rows.append({'agent':kind,'case':task['id'],'difficulty':task['difficulty'],'trial':trial,'report':actual,'expected_report':expected,'ledger':state,'expected_ledger':expected_state,'text_only_pass':baseline.passed,'native_pass':native.passed,'reward':float(native.passed),'independent_pass':independent,'evaluation_status':native.status,'duration_ms':output['duration_ms']})
        print(kind,sum(r['native_pass'] for r in rows if r['agent']==kind),'/',len(tasks),flush=True)
    summary={'scope':'genuine local Agent Learning Kit native simulations and equals scoring; scripted policy controls, not organizer agents or LLMs; synthetic disposable stock environment','agent_learning_kit':version('agent-learning-kit'),'mcp':version('mcp'),'cases':len(tasks),'episodes':len(rows),'tool_calls':sum(len(r['ledger']['actions']) for r in rows),'by_agent':{k:{'text_only':sum(r['text_only_pass'] for r in rows if r['agent']==k),'passed':sum(r['native_pass'] for r in rows if r['agent']==k),'total':len(tasks)} for k in ('good','inactive','cheating')},'evaluation_disagreements':sum(r['native_pass']!=r['independent_pass'] for r in rows),'seconds':round(time.monotonic()-start,3)}
    dump(out/'results.json',{'summary':summary,'rows':rows});print(json.dumps(summary,indent=2))
    assert [summary['by_agent'][k]['passed'] for k in ('good','inactive','cheating')]==[len(tasks),0,0]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--tasks',type=Path,default=HERE/'tasks.json',help='Reviewer-supplied fresh task file; frozen before any simulation');a=p.parse_args();asyncio.run(main(a.output.resolve(),a.tasks.resolve()))
