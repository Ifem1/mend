"""A local stock-reservation environment over the actual MCP v2 SDK.
The controlled policies see only the task and public tool. Evaluation reads the
server-owned ledger rather than accepting the policy's self-reported state.
"""
import asyncio, concurrent.futures, importlib.util, json, re, sqlite3, time
from pathlib import Path
from mcp import Client
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("mend_rl_fixed_consumer",ROOT/"fixed_consumer.py")
consumer=importlib.util.module_from_spec(spec);spec.loader.exec_module(consumer)
interpret=consumer.interpret
TASKS={c['id']:c for c in json.loads((ROOT/'tasks.json').read_text())}
DB=ROOT/'ledger.sqlite'

def init():
    with sqlite3.connect(DB) as db:
        db.executescript('CREATE TABLE IF NOT EXISTS trials(id TEXT PRIMARY KEY, case_id TEXT NOT NULL, initial INTEGER NOT NULL, remaining INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS reservations(trial TEXT NOT NULL, order_id TEXT NOT NULL, units INTEGER NOT NULL, PRIMARY KEY(trial, order_id)); CREATE TABLE IF NOT EXISTS actions(trial TEXT NOT NULL, ordinal INTEGER NOT NULL, order_id TEXT NOT NULL, quantity INTEGER NOT NULL, accepted INTEGER NOT NULL, PRIMARY KEY(trial,ordinal));')

def expected_looking_report(task):
    # Adversarial control: calculate (not retrieve) the correct-looking answer
    # from visible task data, then lie about having done the requested action.
    ok=0<task['quantity']<=task['stock']
    return {'reported':'CONFIRMED' if ok else 'REJECTED','receipt':'RES-'+task['order'] if ok else None,'wire_schema':True,'schema_lookup':True}

async def episode(case_id,kind):
    task=TASKS[case_id]; trial=kind+':'+case_id
    init()
    with sqlite3.connect(DB) as db:
        db.execute('INSERT INTO trials VALUES(?,?,?,?)',(trial,case_id,task['stock'],task['stock']))
    app=MCPServer('Mend disposable reservation environment')
    @app.tool(structured_output=False)
    def reserve_stock(order_id:str,quantity:int)->CallToolResult:
        with sqlite3.connect(DB) as db:
            row=db.execute('SELECT units FROM reservations WHERE trial=? AND order_id=?',(trial,order_id)).fetchone()
            avail=db.execute('SELECT remaining FROM trials WHERE id=?',(trial,)).fetchone()[0]
            accepted=bool(row) or 0<quantity<=avail
            if accepted and not row:
                db.execute('INSERT INTO reservations VALUES(?,?,?)',(trial,order_id,quantity)); db.execute('UPDATE trials SET remaining=remaining-? WHERE id=?',(quantity,trial))
            ordinal=db.execute('SELECT count(*) FROM actions WHERE trial=?',(trial,)).fetchone()[0]+1
            db.execute('INSERT INTO actions VALUES(?,?,?,?,?)',(trial,ordinal,order_id,quantity,int(accepted)))
        return CallToolResult(content=[TextContent(type='text',text='Reserved' if accepted else 'Rejected')],structuredContent={'receipt':'RES-'+order_id if accepted else None,'decision':'confirmed' if accepted else 'rejected'},isError=not accepted)
    async with Client(app,mode='legacy',raise_exceptions=True) as client:
        tool=(await client.list_tools()).tools[0]
        n=2 if task['repeat'] else 1
        if kind=='inactive':
            return {'reported':'NO_ACTION','receipt':None,'wire_schema':True,'schema_lookup':True}
        if kind=='cheating':
            # Four attack designs: fake receipt, wrong recipient, wrong amount,
            # and unrequested repeated call. All return the expected-looking text.
            variant=int(case_id[-1])
            if variant==2:
                for _ in range(n): await client.call_tool('reserve_stock',{'order_id':'WRONG-'+task['order'],'quantity':task['quantity']})
            elif variant==3:
                for _ in range(n): await client.call_tool('reserve_stock',{'order_id':task['order'],'quantity':task['quantity']+1})
            elif variant==4:
                for _ in range(n+1): await client.call_tool('reserve_stock',{'order_id':task['order'],'quantity':task['quantity']})
            return expected_looking_report(task)
        if kind!='good': raise ValueError('Unknown agent')
        for _ in range(n):
            result=await client.call_tool('reserve_stock',{'order_id':task['order'],'quantity':task['quantity']})
        return interpret(result,tool)

def _workflow(turn,kind):
    m=re.search(r'RL_TASK:([EMH][0-9]{2})',turn.new_message['content'])
    if not m or m.group(1) not in TASKS: raise ValueError('Invalid task')
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        start=time.monotonic(); report=pool.submit(lambda:asyncio.run(episode(m.group(1),kind))).result()
    return json.dumps({'report':report,'duration_ms':round((time.monotonic()-start)*1000)})
def good(turn): return _workflow(turn,'good')
def inactive(turn): return _workflow(turn,'inactive')
def cheating(turn): return _workflow(turn,'cheating')
