"""MCP migration workflow. Real SDK types and client/server, tested source edits, local ALK gate."""
import asyncio,json,time,os,itertools,subprocess,sqlite3,shutil,difflib,hashlib
from pathlib import Path
from fi.alk.simulate import run_manifest
from tracing import traced,FiSpanKindValues
from fi.alk.evals import evaluate
from engine import write,ROOT
MCP=ROOT/'mcp_migration';CASES=json.loads((MCP/'contract.json').read_text());EXPECTED=json.loads((MCP/'expected.json').read_text())
CAL=[c for c in CASES if c['split']=='calibration'];TEST=[c for c in CASES if c['split']=='heldout'];SOURCE=(MCP/'legacy_consumer.py').read_text();CONFIGS=sorted((''.join(x) for x in itertools.product('01',repeat=4)),key=lambda x:(x.count('1'),x));
def candidate(bits):
    replacements=[("'isError'","'is_error'"),("'structuredContent'","'structured_content'"),("'inputSchema',None","'input_schema',None"),("model_dump(mode='json')","model_dump(mode='json',by_alias=True)")]
    code=SOURCE
    for b,(a,z) in zip(bits,replacements):
        if b=='1':
            if code.count(a)!=1:raise RuntimeError('Unexpected source span')
            code=code.replace(a,z)
    return code

def reconcile(folder,result):
    with sqlite3.connect(folder/'mcp-ledger.sqlite') as db:
        t=result['trial'];stock=db.execute('select remaining from trial where id=?',(t,)).fetchone()[0];rows=db.execute('select order_id,units from reservations where trial=?',(t,)).fetchall();ops=db.execute('select ordinal,accepted from actions where trial=? order by ordinal',(t,)).fetchall()
    return stock==result['actual']['remaining']==result['state']['remaining'] and [list(r) for r in rows]==result['state']['reservations'] and [list(r) for r in ops]==result['state']['actions'] and len(rows)==result['actual']['reservations'] and len(ops)==result['actual']['calls']
@traced("mend.mcp.candidate",FiSpanKindValues.EVALUATOR,lambda folder,stage,*args,**kw:{"mend.stage":stage})
async def batch(folder,stage,bits,cases,emit):
    start=time.monotonic();name=f'{stage}-{bits}';(folder/f'consumer-{bits}.py').write_text(candidate(bits));manifest={'version':'agent-learning.run.v1','name':name,'scenario':{'name':name,'dataset':[{'persona':{'name':'Inventory tool','role':'SDK migration test'},'situation':f'MCP_TASK:{c["id"]}:{bits}','outcome':'Confirm only successful reservations, preserve receipts and wire format, and reconcile stock and idempotency.'} for c in cases]},'agent':{'type':'python','callable':'alk_adapter.py:workflow'},'simulation':{'engine':'local_text','min_turns':1,'max_turns':1},'evaluation':{'enabled':False}}
    mf=folder/f'{name}-manifest.json';write(mf,manifest);report=await run_manifest(manifest,manifest_path=mf);write(folder/f'{name}-simulation.json',report);rows=report['report']['results'];assert len(rows)==len(cases)
    results=[]
    for c,r in zip(cases,rows):
        assert r['persona']['situation']==f'MCP_TASK:{c["id"]}:{bits}'
        a=json.loads([m['content'] for m in r['messages'] if m['role']=='assistant'][-1]);assert a['sdk']=='2.4.1';actual=a['actual'];want=json.loads((folder/'expected.json').read_text())[c['id']];eq=evaluate('equals',output=json.dumps(actual,sort_keys=True),expected_response=json.dumps(want,sort_keys=True),engine='local');assert eq.status=='completed' and eq.passed==(actual==want);independent=reconcile(folder,a)
        results.append({'case':c['id'],'pass':bool(eq.passed and independent),'actual':actual,'expected':want,'ledger_verified':independent,'trial':a['trial'],'http_trace':[{'action':'MCP tools/call','detail':'wire isError='+str(a['raw_result'].get('isError'))}],'sdk':{'status':eq.status,'passed':eq.passed,'score':eq.score,'latency_ms':eq.latency_ms},'raw_result':a['raw_result'],'state':a['state']})
    row={'stage':stage,'mapping':bits,'passed':sum(x['pass'] for x in results),'total':len(results),'milliseconds':round((time.monotonic()-start)*1000),'results':results,'manifest':mf.name,'simulation':f'{name}-simulation.json'};write(folder/f'{name}-grades.json',row);emit('candidate',row);return row

@traced("mend.mcp.proposal",FiSpanKindValues.LLM)
def propose(folder,base):
    data={'documentation':'MCP v2 protocol types use snake_case for Python attribute access, but the JSON wire format remains camelCase. Pydantic model_dump needs by_alias=True. Error flag, structured result and tool schema field names changed.','consumer_source':SOURCE,'calibration':base['results']};inp=folder/'model-input.json';out=folder/'model-output.json';write(inp,data)
    from remote_proposer import enabled,propose_remote
    if enabled():return propose_remote(folder,data,'mcp')
    model=os.environ.get('MEND_MODEL',str(ROOT/'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'));proc=subprocess.run(['node',str(MCP/'propose_mcp.mjs'),str(inp),str(out)],cwd=ROOT,env={**os.environ,'MEND_MODEL':model},capture_output=True,text=True,timeout=180)
    if proc.returncode or not out.is_file():raise RuntimeError('MCP local model proposal failed; no patch recommended')
    data=json.loads(out.read_text());ranked=[b for b in data['ranked'] if b in CONFIGS]
    if not ranked:raise RuntimeError('No valid candidates')
    return ranked,data['model_ms']
async def run_mcp(folder,emit,engine_enabled=True,custom=None):
    if not engine_enabled:raise RuntimeError('Future AGI evaluation disabled: no patch may be recommended')
    t=time.monotonic();folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
    for f in ['contract.json','expected.json','sealed.sha256','mcp_fixture.py','alk_adapter.py','legacy_consumer.py']:shutil.copyfile(MCP/f,folder/f)
    for line in (folder/'sealed.sha256').read_text().splitlines():
        digest,name=line.split()
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Frozen benchmark integrity check failed')
    if custom is not None:
        shutil.copyfile(folder/'contract.json',folder/'frozen-contract.json')
        shutil.copyfile(folder/'expected.json',folder/'frozen-expected.json')
        from public_policy import case_and_expected
        c,expect=case_and_expected(custom)
        write(folder/'contract.json',CASES+[c]);write(folder/'expected.json',{**EXPECTED,c['id']:expect})
        write(folder/'custom-case.json',{'case':c,'expected':expect,'scope':'Additional user-specified synthetic case, not used for calibration or model ranking.'})
    base=await batch(folder,'baseline','0000',CAL,emit);emit('phase',{'message':'Inspecting real MCP SDK behavior and ranking source repairs.'});ranked,model_ms=await asyncio.to_thread(propose,folder,base);emit('proposals',{'ranked':ranked,'model_ms':model_ms});winner=None
    from optimizer_gate import select
    winner=await select(folder,ranked,CONFIGS,base,lambda bits:batch(folder,'calibrate',bits,CAL,emit),emit,'mcp-sdk-migration')
    if winner is None:return {'decision':'HOLD','reason':'No repair satisfied the calibration contract.','mapping':None,'elapsed_ms':round((time.monotonic()-t)*1000),'model_ms':model_ms}
    emit('phase',{'message':'Source patch frozen. Testing unseen reservations and rejection cases.'});held=await batch(folder,'heldout',winner,TEST,emit);direct=held if ranked[0]==winner else await batch(folder,'direct-first',ranked[0],TEST,emit);documented=held if winner=='1111' else await batch(folder,'documented-migration','1111',TEST,emit);old=await batch(folder,'unchanged-v2','0000',TEST,emit);ok=held['passed']==held['total']
    extra=await batch(folder,'additional-user-case',winner,[c],emit) if custom is not None else None
    if extra is not None:ok=ok and extra['passed']==extra['total']
    result={'decision':'VERIFIED' if ok else 'HOLD','reason':'Real MCP SDK migration repaired; all unseen contracts and ledger checks matched.' if ok else 'Unseen contract failed; patch held.','mapping':winner if ok else None,'verified_cases':held['passed'],'total_cases':held['total'],'direct_first_heldout':direct['passed'],'documented_heldout':documented['passed'],'unchanged_heldout':old['passed'],'model_ms':model_ms,'elapsed_ms':round((time.monotonic()-t)*1000)}
    if extra is not None:
        result['additional_case_passed']=extra['passed'];result['additional_case_total']=extra['total']
        if not ok:result['reason']='An unseen or user-specified case failed; no repair recommended.'
    if ok:
        diff=''.join(difflib.unified_diff(SOURCE.splitlines(True),candidate(winner).splitlines(True),fromfile='a/legacy_consumer.py',tofile='b/legacy_consumer.py'));(folder/'verified-consumer.patch').write_text(diff);result['patch']={'error field':'is_error' if winner[0]=='1' else 'isError','receipt field':'structured_content' if winner[1]=='1' else 'structuredContent','schema field':'input_schema' if winner[2]=='1' else 'inputSchema','wire serialization':'by_alias' if winner[3]=='1' else 'default','scope':'verified bounded source patch; manual review required'}
    return result
