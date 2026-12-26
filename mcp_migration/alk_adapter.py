import asyncio,re,json,concurrent.futures,importlib.util
from pathlib import Path
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('fixture',root/'mcp_fixture.py');fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
cases={c['id']:c for c in json.loads((root/'contract.json').read_text())}
def workflow(turn):
    match=re.search(r'MCP_TASK:([CT][0-9]{2}):([01]{4})',turn.new_message['content'])
    if not match:raise ValueError('Invalid task marker')
    case,bits=match.groups()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        answer=pool.submit(lambda:asyncio.run(fixture.run(cases[case],str(root/f'consumer-{bits}.py'),str(root/'mcp-ledger.sqlite')))).result()
    return json.dumps(answer,sort_keys=True)
