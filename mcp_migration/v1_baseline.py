"""Run the pinned v1 SDK (in its own venv) for pre/post behavior evidence."""
import json,asyncio
from pathlib import Path
from mcp_fixture import run
p=Path(__file__).resolve().parent
async def main():
    cases=json.loads((p/'contract.json').read_text());gold=json.loads((p/'expected.json').read_text());rows=[]
    for c in cases:
        r=await run(c,p/'legacy_consumer.py',p/'v1-ledger.sqlite');rows.append({'case':c['id'],'split':c['split'],'pass':r['actual']==gold[c['id']],**r})
    (p/'v1-baseline.json').write_text(json.dumps(rows,indent=2));print('v1 baseline',sum(r['pass'] for r in rows),'/',len(rows),flush=True)
asyncio.run(main())
