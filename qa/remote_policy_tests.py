"""Simulated remote response tests only. No external inference, no secret."""
import os,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
import remote_proposer as r
class Response:
 def __init__(self,obj):self.obj=obj
 def __enter__(self):return self
 def __exit__(self,*_):pass
 def read(self):return json.dumps(self.obj).encode()
class RemotePolicy(unittest.TestCase):
 def test_unverified_no_requests(self):
  with patch.dict(os.environ,{'MEND_PROVIDER':'openrouter-free','MEND_OPENROUTER_FREE_CONFIRMED':'no'},clear=True),patch.object(r.urllib.request,'urlopen') as u:
   with self.assertRaises(RuntimeError):r.propose_remote(Path('/tmp'),{},'mcp')
   u.assert_not_called()
 def test_provider_boundaries(self):
  catalog={'data':[{'id':r.OPENROUTER_MODEL,'pricing':{'prompt':'0','completion':'0'}}]}
  answer={'model':r.OPENROUTER_MODEL,'usage':{'cost':0},'choices':[{'message':{'content':'{"ranked":["1111","1011","bad"]}'}}]}
  with tempfile.TemporaryDirectory() as tmp,patch.object(r,'ROOT',Path(tmp)),patch.dict(os.environ,{'MEND_PROVIDER':'openrouter-free','MEND_OPENROUTER_FREE_CONFIRMED':'yes','OPENROUTER_API_KEY':'FAKE_TEST_KEY'},clear=True):
   with patch.object(r.urllib.request,'urlopen',side_effect=[Response(catalog),Response(answer)]) as u:
    result=r.propose_remote(Path(tmp),{'dummy':'fictional'},'mcp')
    self.assertEqual(result[0],['1111','1011'])
    req=u.call_args_list[1].args[0];body=json.loads(req.data);self.assertEqual(body['model'],r.OPENROUTER_MODEL);self.assertFalse(body['provider']['allow_fallbacks']);self.assertNotIn('models',body);self.assertNotIn('plugins',body)
    self.assertNotIn('FAKE_TEST_KEY',(Path(tmp)/'model-output.json').read_text())
   with patch.object(r.urllib.request,'urlopen',side_effect=[Response({'data':[]})]) as u:
    with self.assertRaises(RuntimeError):r.propose_remote(Path(tmp),{},'mcp')
    self.assertEqual(u.call_count,1)
   with patch.object(r.urllib.request,'urlopen',side_effect=[Response(catalog),Response({**answer,'usage':{'cost':0.001}})]) as u:
    with self.assertRaises(RuntimeError):r.propose_remote(Path(tmp),{},'mcp')
    self.assertEqual(u.call_count,2)
 def test_workers_failure_is_safe_and_not_retried(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(r,'ROOT',Path(tmp)),patch.dict(os.environ,{'MEND_PROVIDER':'workers-ai','MEND_WORKERS_AI_FREE_CONFIRMED':'yes','CF_ACCOUNT_ID':'a'*32,'CF_WORKERS_AI_TOKEN':'FAKE_TEST_SECRET'},clear=True):
   failures=[(r.urllib.error.HTTPError('https://example.com/private',403,'FAKE_TEST_SECRET',None,None),'HTTP 403'),(r.urllib.error.URLError('FAKE_TEST_SECRET'),'network connection failed')]
   for failure,expected in failures:
    with patch.object(r.urllib.request,'urlopen',side_effect=failure) as u:
     with self.assertRaises(RuntimeError) as ctx:r.propose_remote(Path(tmp),{},'mcp')
     self.assertIn(expected,str(ctx.exception));self.assertNotIn('FAKE_TEST_SECRET',str(ctx.exception));self.assertNotIn('example.com',str(ctx.exception));u.assert_called_once()
 def test_current_workers_model_response(self):
  answer={'success':True,'result':{'model':'@cf/meta/llama-3.3-70b-json','response':{'ranked':['1111','0010']},'choices':[{'finish_reason':'stop','message':{'content':None}}],'usage':{'neurons':22}}}
  env={'MEND_PROVIDER':'workers-ai','MEND_WORKERS_AI_FREE_CONFIRMED':'yes','CF_ACCOUNT_ID':'a'*32,'CF_WORKERS_AI_TOKEN':'FAKE_TEST_SECRET'}
  with tempfile.TemporaryDirectory() as tmp,patch.object(r,'ROOT',Path(tmp)),patch.dict(os.environ,env,clear=True):
   with patch.object(r.urllib.request,'urlopen',return_value=Response(answer)) as u:
    self.assertEqual(r.propose_remote(Path(tmp),{},'mcp')[0],['1111','0010']);self.assertEqual(json.loads(u.call_args.args[0].data)['response_format']['type'],'json_object');u.assert_called_once();proof=(Path(tmp)/'model-output.json').read_text();self.assertEqual(json.loads(proof)['requested_model'],r.MODEL);self.assertEqual(json.loads(proof)['model'],'@cf/meta/llama-3.3-70b-json');self.assertNotIn('FAKE_TEST_SECRET',proof)
   answer['result']['choices'][0]['finish_reason']='length'
   with patch.object(r.urllib.request,'urlopen',return_value=Response(answer)) as u:
    with self.assertRaises(RuntimeError):r.propose_remote(Path(tmp),{},'mcp')
    u.assert_called_once()
if __name__=='__main__':unittest.main()
