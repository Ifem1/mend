"""Bounded hosted QA: one live MCP repair, one possible no-op control, no traffic flood."""
import os, json, time, pathlib, re, sys, subprocess, zipfile, hashlib
from playwright.sync_api import sync_playwright,expect
base=os.getenv('MEND_TEST_BASE','https://mend-verification-production.up.railway.app'); out=pathlib.Path(os.getenv('MEND_TEST_OUTPUT','qa/stress-output'));out.mkdir(parents=True,exist_ok=True)
# Only opt into test proxy's CA exception on a controlled QA computer.
proxy=os.getenv('MEND_TEST_PROXY');qa_untrusted_proxy=os.getenv('MEND_TEST_PROXY_CA_UNTRUSTED')=='1'
checks=[]
def passed(name,detail=None):
 checks.append({'check':name,'status':'PASS','detail':detail});print('PASS',name,detail or '',flush=True);(out/'checks.json').write_text(json.dumps(checks,indent=2))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('MEND_TEST_CHROMIUM'),args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'],proxy={'server':proxy} if proxy else None)
 ctx=b.new_context(viewport={'width':1440,'height':900},ignore_https_errors=qa_untrusted_proxy,reduced_motion='reduce',accept_downloads=True);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 r=page.goto(base,timeout=45000);assert r.status==200;expect(page.get_by_role('button',name='Open verification lab')).to_be_visible();passed('Fresh signed-out homepage')
 page.get_by_role('button',name='Open verification lab').click();expect(page.locator('#release')).to_have_value('M01');page.locator('#custom-case summary').click();page.check('#custom-enable');page.check('#custom-repeat')
 page.fill('#custom-stock','3.5');page.click('#run');expect(page.locator('#description')).to_contain_text('Enter whole numbers');passed('Invalid fractional stock rejected client-side')
 page.fill('#custom-stock','37');page.fill('#custom-quantity','38');capture={}
 def lost_response(route):
  capture['payload']=route.request.post_data_json
  reply=route.fetch(timeout=45000);capture['status']=reply.status;capture['run']=reply.json();route.abort('failed')
 page.route('**/api/run',lost_response);page.click('#run');expect(page.locator('#status')).to_have_text(re.compile('RUNNING|CHECKING REQUEST'),timeout=45000);page.unroute('**/api/run');assert capture['status']==202,capture;rid=capture['run']['id'];payload=capture['payload'];(out/'request.json').write_text(json.dumps({'id':rid,'payload':payload},indent=2));passed('Server accepted job but browser response was deliberately lost',rid)
 page.reload(timeout=45000);expect(page.locator('#workspace')).to_be_visible();expect(page.locator('#custom-stock')).to_have_value('37');expect(page.locator('#custom-quantity')).to_have_value('38');passed('Refresh recovered custom inputs and original job')
 # Read/write references are our own disposable request only.
 for _ in range(2):
  r=page.request.post(base+'/api/run',data=payload,timeout=45000);assert r.status==202 and r.json()=={'id':rid,'reused':True},(r.status,r.text());passed('Exact request replay returns same run ID',rid)
 r=page.request.post(base+'/api/run',data={**payload,'custom':{'stock':1,'quantity':1,'repeat':False}},timeout=45000);assert r.status==409;passed('Conflicting reuse rejected (409)')
 state=page.request.get(base+'/api/run/'+rid,timeout=45000).json()
 if state['status']=='running':
  r=page.request.post(base+'/api/run',data={'release':'R00','request_id':'1'*32},timeout=45000)
  if r.status==202:passed('Independent control accepted after original completed',r.json()['id'])
  else:assert r.status in (409,429);passed('Independent overlapping job rejected',r.status)
 else:print('SKIP overlapping request: verification already completed',flush=True)
 other=b.new_page(ignore_https_errors=qa_untrusted_proxy);other.goto(base,timeout=45000);expect(other.locator('#home')).to_be_visible();other.close();passed('Independent browser not redirected to another visitor run')
 expect(page.locator('#status')).to_have_text('VERIFIED',timeout=240000);expect(page.locator('#heldout')).to_have_text('8/8');expect(page.locator('#description')).to_contain_text('Extra user case: 1/1');job=page.request.get(base+'/api/run/'+rid,timeout=45000).json();(out/'hosted-result.json').write_text(json.dumps(job,indent=2));actual=[e['data']['results'][0]['actual'] for e in job['events'] if e['kind']=='candidate' and e['data']['stage']=='additional-user-case'][0];assert actual['reported']=='REJECTED' and actual['remaining']==37 and actual['calls']==2 and actual['reservations']==0;passed('Actual unseen insufficient-stock duplicate preserves balance',actual)
 with page.expect_download(timeout=45000) as dl:page.click('#download')
 zpath=out/'hosted-stress-evidence.zip';dl.value.save_as(str(zpath));sub=out/'verified';sub.mkdir(exist_ok=True);zipfile.ZipFile(zpath).extractall(sub);verify=json.loads(subprocess.check_output([sys.executable,str(sub/'verify_bundle.py')],text=True));assert not verify['errors'] and verify['heldout_passed']==8 and verify['additional_passed']==1;passed('Independent evidence bundle verification',{**verify,'sha256':hashlib.sha256(zpath.read_bytes()).hexdigest()})
 page.screenshot(path=str(out/'verified-desktop.png'),full_page=True)
 # Every malformed request must fail before resource allocation; no real model calls for these.
 bad=[{'release':'NOPE'},{'release':'M01','custom':{'stock':True,'quantity':1,'repeat':False}},{'release':'M01','custom':{'stock':-1,'quantity':1,'repeat':False}},{'release':'M01','custom':{'stock':1,'quantity':1.3,'repeat':False}},{'release':'M01','custom':{'stock':1,'quantity':1,'repeat':False,'url':'https://example.com'}},{'release':'M01','request_id':'not-a-uuid'},{'release':'R00','custom':{'stock':1,'quantity':1,'repeat':False}},{'release':'M01','evaluate':'yes'},{'release':'M01','code':'print(123)'}]
 for n,x in enumerate(bad):
  r=page.request.post(base+'/api/run',data=x,timeout=45000);assert r.status==400,(n,r.status);passed(f'Malformed request {n+1} blocked',400)
 r=page.request.post(base+'/api/run',data={'release':'R00'},headers={'Origin':'https://example.com'},timeout=45000);assert r.status==403;passed('Foreign origin blocked',403)
 r=page.request.post(base+'/api/run',data='plain',headers={'Content-Type':'text/plain'},timeout=45000);assert r.status==415;passed('Wrong content type blocked',415)
 # Navigation + keyboard + responsive checks with a fresh context at each width.
 for w in (360,390,768,1024,1440):
  m=b.new_page(viewport={'width':w,'height':900},ignore_https_errors=qa_untrusted_proxy,reduced_motion='reduce'); errs=[];m.on('pageerror',lambda e:errs.append(str(e)));m.goto(base,timeout=45000);expect(m.locator('#home')).to_be_visible()
  for name,id in [('Workspace','workspace'),('Run history','runs'),('How it works','guide'),('Home','home')]:
   m.get_by_role('button',name=name,exact=True).click();expect(m.locator('#'+id)).to_be_visible();assert m.evaluate('()=>document.documentElement.scrollWidth<=innerWidth'),(w,name);passed(f'{w}px {name}: navigation and no horizontal overflow')
  m.get_by_role('button',name='Workspace',exact=True).click();m.locator('#custom-case summary').click();assert m.evaluate('()=>document.documentElement.scrollWidth<=innerWidth');m.screenshot(path=str(out/f'workspace-{w}.png'),full_page=True);assert not errs,errs;m.close()
 assert not errors,errors;passed('No uncaught browser JavaScript exceptions')
 b.close()
print('COMPLETE',len(checks),'passing checks',flush=True)
