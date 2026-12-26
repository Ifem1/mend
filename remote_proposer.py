"""Optional free-plan-only Workers AI inference; disabled unless explicitly configured.
No secret is included in reports. Fail closed; no automatic retries or paid fallback.
"""
import os,json,time,re,urllib.request,urllib.error,sqlite3
from pathlib import Path
from engine import ROOT,write
MODEL='@cf/meta/llama-3.3-70b-instruct-fp8-fast'
WORKERS_MODEL_IDENTITIES={MODEL,'@cf/meta/llama-3.3-70b-json'}
OPENROUTER_MODEL='google/gemma-4-26b-a4b-it:free'

def enabled():return os.getenv('MEND_PROVIDER') in ('workers-ai','openrouter-free')

def propose_remote(folder, data, family):
    provider=os.getenv('MEND_PROVIDER')
    if provider=='workers-ai':
        if os.getenv('MEND_WORKERS_AI_FREE_CONFIRMED')!='yes':raise RuntimeError('Free inference plan has not been verified; no model call made')
        account=os.getenv('CF_ACCOUNT_ID','');token=os.getenv('CF_WORKERS_AI_TOKEN','')
        if not re.fullmatch(r'[a-f0-9]{32}',account) or not token:raise RuntimeError('Server inference configuration incomplete; no model call made')
        model=MODEL;url=f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{MODEL}'
    elif provider=='openrouter-free':
        if os.getenv('MEND_OPENROUTER_FREE_CONFIRMED')!='yes':raise RuntimeError('Free inference access has not been verified; no model call made')
        token=os.getenv('OPENROUTER_API_KEY','');model=OPENROUTER_MODEL
        if not token:raise RuntimeError('Server inference configuration incomplete; no model call made')
        url='https://openrouter.ai/api/v1/chat/completions'
        try:
            with urllib.request.urlopen('https://openrouter.ai/api/v1/models',timeout=15) as resp:catalog=json.load(resp)
            chosen=next(x for x in catalog['data'] if x['id']==model)
            if float(chosen['pricing']['prompt'])!=0 or float(chosen['pricing']['completion'])!=0:raise ValueError()
        except Exception:raise RuntimeError('Free model catalog verification failed; no inference requested') from None
    else:raise RuntimeError('Unsupported inference provider')
    # Application quota persists until service restart; confirmed provider Free plan enforces the hard limit.
    today=time.strftime('%Y-%m-%d',time.gmtime())
    with sqlite3.connect(ROOT/'inference-quota.sqlite') as db:
        db.execute('CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY,n INTEGER)');db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT n FROM usage WHERE day=?',(today,)).fetchone()
        if r and r[0]>=20:raise RuntimeError('Daily public demo inference limit reached; no model call made')
        db.execute('INSERT INTO usage(day,n) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET n=n+1',(today,))
    semantics=('bits: error field isError/is_error, receipt structuredContent/structured_content, schema inputSchema/input_schema, wire model_dump default/by_alias' if family=='mcp' else 'bits: quantity units/cartons, recipient address/customer, completion reply/poll, lookup order/operation')
    prompt='Rank three distinct four-bit candidate repairs. Each 0 denotes first alternative, 1 second. '+semantics+'. Output JSON {"ranked":["0000","0001","0010"]} only. Reconcile facts with expectations; never claim a repair was executed.'
    body={'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps(data,sort_keys=True)}],'max_tokens':300,'temperature':0,'response_format':{'type':'json_object'}}
    if len(body['messages'][1]['content'])>24000:raise RuntimeError('Input exceeds bounded demo limit')
    if provider=='openrouter-free':body.update(model=model,provider={'allow_fallbacks':False},usage={'include':True})
    start=time.monotonic();req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
    try:
        with urllib.request.urlopen(req,timeout=60) as resp:result=json.load(resp)
    except urllib.error.HTTPError as exc:
        # Only report the numeric provider status; do not expose URLs, headers, or response bodies.
        raise RuntimeError(f'Hosted model request rejected (HTTP {int(exc.code)}); no repair recommended') from None
    except (urllib.error.URLError,TimeoutError):
        raise RuntimeError('Hosted model network connection failed or timed out; no repair recommended') from None
    reported_model=model
    if provider=='openrouter-free':
        if result.get('model') not in (model,model.removesuffix(':free')):raise RuntimeError('Unexpected model identity; verification held')
        usage=result.get('usage') or {}
        if 'cost' not in usage or float(usage['cost'])!=0:raise RuntimeError('Unexpected nonzero inference cost; verification held')
        raw=result.get('choices',[{}])[0].get('message',{}).get('content')
    else:
        out=result.get('result') or {}
        reported_model=out.get('model')
        if not result.get('success') or reported_model not in WORKERS_MODEL_IDENTITIES:raise RuntimeError('Unexpected model identity; verification held')
        choices=out.get('choices') or []
        if not choices or choices[0].get('finish_reason')!='stop':raise RuntimeError('Invalid hosted model response; no repair recommended')
        raw=out.get('response')
        if raw is None:raw=(choices[0].get('message') or {}).get('content')
        usage=out.get('usage')
    value=json.loads(raw) if isinstance(raw,str) else raw
    if not isinstance(value,dict) or not isinstance(value.get('ranked'),list):raise RuntimeError('Invalid hosted model response; no repair recommended')
    ranked=list(dict.fromkeys(b for b in value['ranked'] if isinstance(b,str) and re.fullmatch('[01]{4}',b)))[:3]
    if not ranked:raise RuntimeError('No valid hosted repair candidates')
    ms=round((time.monotonic()-start)*1000);write(Path(folder)/'model-output.json',{'provider':'OpenRouter (free)' if provider=='openrouter-free' else 'Workers AI','model':reported_model,'requested_model':model,'ranked':ranked,'model_ms':ms,'usage':usage});return ranked,ms
