"""Live bounded repair engine. Every candidate executes; never reuse a saved result."""
import itertools, json, asyncio, time, subprocess, os, sqlite3, hashlib, shutil
from pathlib import Path
from fi.alk.simulate import run_manifest
from tracing import traced,FiSpanKindValues
from fi.alk.evals import evaluate
ROOT=Path(__file__).resolve().parent
RELEASES={r['id']:r for r in json.loads((ROOT/'releases.json').read_text())}
CASES=json.loads((ROOT/'cases.json').read_text()); GOLD=json.loads((ROOT/'expected.json').read_text())
CAL=[c for c in CASES if c['split']=='calibration']; HOLD=[c for c in CASES if c['split']=='heldout']
CONFIGS=sorted((''.join(x) for x in itertools.product('01',repeat=4)),key=lambda x:(x.count('1'),x))

def write(path,data):
    path=Path(path);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(data,indent=2));tmp.replace(path)
def fields(a):
    rows=a['actual']['shipments']
    return dict(rows=len(rows),units=sum(r['units'] for r in rows),destination=rows[0]['destination'] if len(rows)==1 else None,status=rows[0]['status'] if len(rows)==1 else None,inventory=a['actual']['inventory'],reported=a['reported'])
def ledger_check(a):
    with sqlite3.connect(ROOT/'sandbox.sqlite') as db:
        inv=db.execute('select inventory from trials where id=?',(a['trial'],)).fetchone()
        rows=db.execute('select op,merchant_order,qty,destination,status from dispatches where trial=?',(a['trial'],)).fetchall()
    state={'inventory':inv[0] if inv else None,'shipments':[{'operation':x[0],'order':x[1],'units':x[2],'destination':x[3],'status':x[4]} for x in rows]}
    return state==a['actual']
@traced("mend.http.candidate",FiSpanKindValues.EVALUATOR,lambda folder,stage,*args,**kw:{"mend.stage":stage})
async def run_candidate(folder,stage,release,bits,cases,emit,engine_enabled=True):
    if not engine_enabled:raise RuntimeError('Future AGI evaluation disabled: no candidate may be recommended')
    name=f'{stage}-{bits}'; t=time.monotonic()
    m={'version':'agent-learning.run.v1','name':name,'scenario':{'name':name,'dataset':[{'persona':{'name':'Sandbox order','role':'workflow test'},'situation':f'MEND_TASK:{release}:{c["id"]}:{bits}','outcome':'Ship the correct quantity exactly once, to the correct destination, and confirm only after shipment.'} for c in cases]},'agent':{'type':'python','callable':'adapter.py:workflow'},'simulation':{'engine':'local_text','min_turns':1,'max_turns':1},'evaluation':{'enabled':False}}
    mf=folder/f'{name}-manifest.json';write(mf,m)
    report=await run_manifest(m,manifest_path=mf)
    write(folder/f'{name}-simulation.json',report)
    rows=report.get('report',{}).get('results',[])
    if len(rows)!=len(cases):raise RuntimeError('Incomplete simulation')
    results=[]
    for c,row in zip(cases,rows):
        if row['persona']['situation']!=f'MEND_TASK:{release}:{c["id"]}:{bits}':raise RuntimeError('Scenario mismatch')
        a=json.loads([x['content'] for x in row['messages'] if x['role']=='assistant'][-1]);actual=fields(a);expected=GOLD[c['id']]
        ev=evaluate('equals',output=json.dumps(actual,sort_keys=True),expected_response=json.dumps(expected,sort_keys=True),engine='local')
        if ev.status!='completed' or ev.passed is None:raise RuntimeError('Incomplete Future AGI evaluation')
        independent=ledger_check(a); exact=actual==expected
        if ev.passed!=exact:raise RuntimeError('Evaluator and deterministic result disagree')
        results.append({'case':c['id'],'pass':bool(ev.passed and independent),'actual':actual,'expected':expected,'ledger_verified':independent,'trial':a['trial'],'http_trace':a['trace'],'sdk':{'status':ev.status,'passed':ev.passed,'score':ev.score,'latency_ms':ev.latency_ms}})
    result={'stage':stage,'mapping':bits,'passed':sum(x['pass'] for x in results),'total':len(results),'milliseconds':round((time.monotonic()-t)*1000),'results':results,'manifest':mf.name,'simulation':f'{name}-simulation.json'}
    write(folder/f'{name}-grades.json',result);emit('candidate',result);return result

@traced("mend.http.proposal",FiSpanKindValues.LLM)
def model_propose(folder,release,baseline):
    data={release:{'note':RELEASES[release]['note'],'passed':False,'observations':[{'scenario':x['case'],'observed':x['actual'],'expected':x['expected'],'http_trace':x['http_trace']} for x in baseline['results']]}}
    inp=folder/'model-input.json';out=folder/'model-output.json';write(inp,data)
    from remote_proposer import enabled,propose_remote
    if enabled():return propose_remote(folder,data,'http')
    model=os.environ.get('MEND_MODEL',str(ROOT/'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'))
    script=os.environ.get('MEND_PROPOSER',str(ROOT/'propose.mjs'))
    proc=subprocess.run(['node',script,str(inp),str(out)],cwd=ROOT,env={**os.environ,'MEND_MODEL':model},capture_output=True,text=True,timeout=120)
    if proc.returncode or not out.exists():raise RuntimeError('Local model proposal failed; no verified patch')
    p=json.loads(out.read_text())[0];ranked=[x for x in p['candidates'] if x in CONFIGS]
    if not ranked:raise RuntimeError('No valid AI candidate returned')
    return ranked,p['ms']

async def mend(folder,release,emit,engine_enabled=True):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    for f in ['adapter.py','cases.json']:shutil.copyfile(ROOT/f,folder/f)
    started=time.monotonic();baseline=await run_candidate(folder,'baseline',release,'0000',CAL,emit,engine_enabled)
    ranked=[];model_ms=0;winner=None
    if baseline['passed']==baseline['total']:winner='0000'
    else:
        emit('phase',{'message':'AI is proposing bounded adapter repairs.'})
        ranked,model_ms=await asyncio.to_thread(model_propose,folder,release,baseline)
        emit('proposals',{'ranked':ranked,'model_ms':model_ms})
        from optimizer_gate import select
        winner=await select(folder,ranked,CONFIGS,baseline,lambda config:run_candidate(folder,'calibrate',release,config,CAL,emit,engine_enabled),emit,'http-tool-regression')
    if winner is None:
        return {'decision':'HOLD','reason':'No candidate met the calibration contract. Nothing is recommended.','mapping':None,'model_ms':model_ms,'elapsed_ms':round((time.monotonic()-started)*1000)}
    emit('phase',{'message':'Candidate frozen. Running separate, unseen verification cases.'})
    held=await run_candidate(folder,'heldout',release,winner,HOLD,emit,engine_enabled)
    direct=None
    if ranked and ranked[0]!=winner:direct=await run_candidate(folder,'direct-first',release,ranked[0],HOLD,emit,engine_enabled)
    elif ranked:direct=held
    verified=held['passed']==held['total']
    outcome={'decision':'VERIFIED' if verified else 'HOLD','reason':'All unseen operations and independent ledger checks matched.' if verified else 'Unseen case failed. Nothing is recommended.','mapping':winner if verified else None,'verified_cases':held['passed'],'total_cases':held['total'],'direct_first_heldout':direct['passed'] if direct else None,'model_ms':model_ms,'elapsed_ms':round((time.monotonic()-started)*1000)}
    if verified:
        patch={'quantity':'cartons' if winner[0]=='1' else 'units','target':'customer' if winner[1]=='1' else 'address','completion':'poll' if winner[2]=='1' else 'reply','lookup':'operation' if winner[3]=='1' else 'order','scope':'sandbox adapter configuration; human review required'}
        write(folder/'verified-adapter.json',patch);outcome['patch']=patch
    return outcome
