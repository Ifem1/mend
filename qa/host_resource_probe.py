"""Actual ALK sandbox verification with a fixed synthetic remote-response fixture.
This is a resource probe, NOT a live hosted or model result.
"""
from pathlib import Path
import asyncio,tempfile,json
from unittest.mock import patch
import mcp_engine
with tempfile.TemporaryDirectory() as d,patch.object(mcp_engine,'propose',lambda *args:(['0000','1111'],0)):
    r=asyncio.run(mcp_engine.run_mcp(Path(d),lambda *_:None,True,{'stock':6,'quantity':6,'repeat':True}))
    assert r['decision']=='VERIFIED' and r['additional_case_passed']==1
    print(json.dumps({'test':'SDK resource probe with fixed candidate fixture, no model inference','result':r}))
