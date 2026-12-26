"""Mend's local integration-kit runner. Execute only your own trusted, disposable hooks."""
import argparse,asyncio,json,shutil,subprocess,os,time,re,hashlib,importlib.util
from pathlib import Path
from fi.alk.simulate import run_manifest
from fi.alk.evals import evaluate
from fi.alk.optimize import AgentOptimizer,AgentCandidate,CandidateEvaluation,OptimizationTarget
ROOT=Path(__file__).resolve().parent
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def write(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False))
async def main(src,out):
    if out.exists():raise RuntimeError('Use a new empty output path')
    out.mkdir(parents=True)
    for f in ['contract.json','candidates.json','candidate.py']:shutil.copyfile(src/f,out/f)
    shutil.copyfile(ROOT/'portable_adapter.py',out/'portable_adapter.py')
    write(out/'frozen-sha256.json',{f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['contract.json','candidates.json','candidate.py']})
    cfg=json.loads((out/'candidates.json').read_text());cases=json.loads((out/'contract.json').read_text())
    mappings=cfg['mappings'];width=len(cfg['dimensions'])
    assert 1<=width<=6 and 1<=len(mappings)<=64 and len(set(mappings))==len(mappings) and all(re.fullmatch('[01]{'+str(width)+'}',x) for x in mappings)
    assert cfg['baseline'] in mappings and cfg['reference'] in mappings and 2<=len(cases)<=100 and all(re.fullmatch('[CT][0-9]{2}',c['id']) for c in cases) and len({c['id'] for c in cases})==len(cases)
    cal=[c for c in cases if c['split']=='calibration'];held=[c for c in cases if c['split']=='heldout'];assert cal and held and len(cal)+len(held)==len(cases)
    spec=importlib.util.spec_from_file_location('reconcile',out/'candidate.py');checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    results={};t=time.monotonic()
    async def batch(stage,mapping,data):
        name=stage+'-'+mapping
        manifest={'version':'agent-learning.run.v1','name':name,'scenario':{'name':name,'dataset':[{'persona':{'name':'Business contract','role':'Integration scenario'},'situation':f'PORTABLE:{c["id"]}:{mapping}','outcome':'Match the independently stated integration contract.'} for c in data]},'agent':{'type':'python','callable':'portable_adapter.py:workflow'},'simulation':{'engine':'local_text','min_turns':1,'max_turns':1},'evaluation':{'enabled':False}}
        write(out/(name+'-manifest.json'),manifest);report=await run_manifest(manifest,manifest_path=out/(name+'-manifest.json'));write(out/(name+'-simulation.json'),report)
        rows=report['report']['results'];assert len(rows)==len(data);grades=[]
        for c,r in zip(data,rows):
            assert r['persona']['situation']==f'PORTABLE:{c["id"]}:{mapping}'
            a=json.loads([m['content'] for m in r['messages'] if m['role']=='assistant'][-1])
            observed=a['output'];independent=checker.inspect(a['trial'],str(out/'ledger.sqlite'))
            ev=evaluate('equals',output=canonical(observed),expected_response=canonical(c['expected']),engine='local')
            exact=canonical(observed)==canonical(c['expected']);assert ev.status=='completed' and ev.passed==exact
            grades.append({'id':c['id'],'trial':a['trial'],'observed':observed,'expected':c['expected'],'independent':independent,'passed':exact and canonical(independent)==canonical(observed),'future_agi':ev.passed})
        result={'stage':stage,'mapping':mapping,'passed':sum(x['passed'] for x in grades),'total':len(grades),'grades':grades};write(out/(name+'-grades.json'),result)
        return result
    base=await batch('calibration',cfg['baseline'],cal);results[cfg['baseline']]=base
    inp=out/'model-input.json';write(inp,{'dimensions':cfg['dimensions'],'mappings':mappings,'baseline':base['grades']})
    proc=await asyncio.to_thread(subprocess.run,['node',str(ROOT/'portable_propose.mjs'),str(inp),str(out/'model-output.json')],env={**os.environ,'MEND_MODEL':os.getenv('MEND_MODEL',str(ROOT/'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'))},capture_output=True,text=True,timeout=180)
    if proc.returncode:raise RuntimeError('No valid model proposal; release held')
    rank=json.loads((out/'model-output.json').read_text())['ranked'];assert rank and all(x in mappings for x in rank)
    order=list(dict.fromkeys([cfg['baseline']]+rank+mappings));loop=asyncio.get_running_loop()
    target=OptimizationTarget(name='portable-integration',base_config={'mapping':cfg['baseline']},layers=['integration'],search_space={'mapping':order})
    candidates=[AgentCandidate(id='mapping-'+m,config={'mapping':m},target_name='portable-integration',layers=['integration'],patch={'mapping':m}) for m in order]
    def grade(c):
        m=c.config['mapping']
        if m not in results:results[m]=asyncio.run_coroutine_threadsafe(batch('calibration',m,cal),loop).result(timeout=120)
        r=results[m];return CandidateEvaluation(candidate=c,score=r['passed']/r['total'],reason='Exact outcome and independent state')
    optimizer=await asyncio.to_thread(lambda:AgentOptimizer(target=target,candidates=candidates,evaluate_candidate=grade,auto_diagnose=False).optimize());write(out/'future-agi-optimizer.json',optimizer.model_dump(mode='json'))
    if optimizer.final_score!=1.0:
        write(out/'decision.json',{'decision':'HOLD','reason':'All calibration candidates failed'});return
    winner=optimizer.best_candidate.config['mapping'];assert results[winner]['passed']==len(cal)
    # The candidate is frozen before any held-out data is executed.
    write(out/'frozen-selection.json',{'mapping':winner,'model_first':rank[0]})
    tests=await batch('heldout',winner,held);first=await batch('direct-first',rank[0],held);unchanged=await batch('unchanged',cfg['baseline'],held);reference=await batch('documented-reference',cfg['reference'],held)
    decision={'decision':'VERIFIED' if tests['passed']==len(held) else 'HOLD','mapping':winner if tests['passed']==len(held) else None,'verified':tests['passed'],'total':len(held),'direct_first':first['passed'],'unchanged':unchanged['passed'],'reference':reference['passed'],'calibration_candidates':len(results),'recorded_operations':sum(x['total'] for x in results.values())+sum(x['total'] for x in (tests,first,unchanged,reference)),'elapsed_ms':round((time.monotonic()-t)*1000)}
    write(out/'decision.json',decision);print(json.dumps(decision,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('trusted_fixture',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--i-understand-local-code',action='store_true',required=True);args=parser.parse_args()
    asyncio.run(main(args.trusted_fixture.resolve(),args.output.resolve()))
