"""Actual SDK client/server calls in a local in-memory JSON-RPC transport."""
from importlib.metadata import version
import asyncio,sqlite3,tempfile,json,sys,uuid,importlib.util
from pathlib import Path
from mcp.types import CallToolResult, TextContent
V=version('mcp');MODERN=V.startswith('2.')
if MODERN:
    from mcp import Client
    from mcp.server import MCPServer as Server
else:
    from mcp.server.fastmcp import FastMCP as Server
    from mcp.shared.memory import create_connected_server_and_client_session

async def run(case,consumer_path,dbfile):
    # Provider does not read the evaluation oracle or candidate mapping.
    trial=uuid.uuid4().hex
    with sqlite3.connect(dbfile) as db:
        db.executescript('CREATE TABLE IF NOT EXISTS trial(id TEXT PRIMARY KEY, initial INTEGER, remaining INTEGER);CREATE TABLE IF NOT EXISTS reservations(trial TEXT, order_id TEXT, units INTEGER, PRIMARY KEY(trial,order_id));CREATE TABLE IF NOT EXISTS actions(trial TEXT, ordinal INTEGER, accepted INTEGER, PRIMARY KEY(trial,ordinal));')
        db.execute('INSERT INTO trial VALUES(?,?,?)',(trial,case['stock'],case['stock']))
    app=Server('Disposable stock service')
    @app.tool(structured_output=False)
    def reserve_stock(order_id:str,quantity:int)->CallToolResult:
        with sqlite3.connect(dbfile) as db:
            row=db.execute('select units from reservations where trial=? and order_id=?',(trial,order_id)).fetchone()
            avail=db.execute('select remaining from trial where id=?',(trial,)).fetchone()[0]
            accepted=bool(row) or 0<quantity<=avail
            if accepted and not row:
                db.execute('insert into reservations values(?,?,?)',(trial,order_id,quantity));db.execute('update trial set remaining=remaining-? where id=?',(quantity,trial))
            ordinal=db.execute('select count(*) from actions where trial=?',(trial,)).fetchone()[0]+1
            db.execute('insert into actions values(?,?,?)',(trial,ordinal,int(accepted)))
        details={'receipt':'RES-'+order_id if accepted else None,'decision':'confirmed' if accepted else 'rejected'}
        # The structured MCP response is a genuine SDK object; old camelCase constructor aliases work in both versions.
        return CallToolResult(content=[TextContent(type='text',text='Reserved' if accepted else 'Insufficient or invalid quantity')],structuredContent=details,isError=not accepted)
    spec=importlib.util.spec_from_file_location('consumer',consumer_path);consumer=importlib.util.module_from_spec(spec);spec.loader.exec_module(consumer)
    if MODERN:
        cm=Client(app,mode='legacy',raise_exceptions=True)
    else:
        cm=create_connected_server_and_client_session(app,raise_exceptions=True)
    async with cm as client:
        listed=await client.list_tools();tool=listed.tools[0];r=None
        for _ in range(2 if case['repeat'] else 1):
            r=await client.call_tool('reserve_stock',{'order_id':case['order'],'quantity':case['quantity']})
        result=consumer.interpret(r,tool)
        raw=r.model_dump(by_alias=True,mode='json')
    # Read database independently after client operations, not from returned tool text.
    with sqlite3.connect(dbfile) as db:
        remaining=db.execute('select remaining from trial where id=?',(trial,)).fetchone()[0]
        rows=db.execute('select order_id, units from reservations where trial=?',(trial,)).fetchall();calls=db.execute('select ordinal,accepted from actions where trial=? order by ordinal',(trial,)).fetchall()
    result.update(remaining=remaining,reservations=len(rows),calls=len(calls))
    return {'sdk':V,'trial':trial,'actual':result,'raw_result':raw,'state':{'remaining':remaining,'reservations':rows,'actions':calls}}
if __name__=='__main__':
    c=json.loads(sys.argv[1]); print(json.dumps(asyncio.run(run(c,sys.argv[2],sys.argv[3])),sort_keys=True))
