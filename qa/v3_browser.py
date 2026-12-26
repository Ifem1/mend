from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import json,zipfile,subprocess,sys,time,re,tempfile
root=Path(__file__).resolve().parents[1];qa=root/'qa';base='http://127.0.0.1:8765'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 page=b.new_page(viewport={'width':1440,'height':1000});issues=[];page.on('pageerror',lambda e:issues.append(str(e)))
 page.goto(base);page.get_by_role('button',name='Open verification lab').click();expect(page.locator('#release')).to_have_value('M01')
 page.locator('#custom-case summary').click();page.fill('#custom-stock','31');page.fill('#custom-quantity','32');page.check('#custom-enable');page.check('#custom-repeat')
 # Intercept the browser response only after the server actually receives the request.
 def lose_response(route):
  response=route.fetch();assert response.status==202,response.status
  route.abort('failed')
 page.route('**/api/run',lose_response)
 page.click('#run');expect(page.locator('#status')).to_have_text(re.compile('RUNNING|CHECKING REQUEST'),timeout=30000)
 page.unroute('**/api/run')
 pending=page.evaluate("JSON.parse(localStorage.getItem('mend.pending.v3'))")
 assert pending['request_id']
 found=page.request.get(base+'/api/request/'+pending['request_id']);assert found.ok;rid=found.json()['id']
 replay=page.request.post(base+'/api/run',data={'release':'M01','custom':pending['custom'],'request_id':pending['request_id']});assert replay.ok and replay.json()=={'id':rid,'reused':True}
 wrong=page.request.post(base+'/api/run',data={'release':'M01','custom':{'stock':1,'quantity':1,'repeat':False},'request_id':pending['request_id']});assert wrong.status==409
 other=page.request.post(base+'/api/run',data={'release':'R06'});assert other.status==409
 stranger=b.new_page();stranger.goto(base);expect(stranger.locator('#home')).to_be_visible();stranger.close()
 page.reload();expect(page.locator('#workspace')).to_be_visible();expect(page.locator('#status')).to_have_text('VERIFIED',timeout=200000)
 expect(page.locator('#heldout')).to_have_text('8/8');expect(page.locator('#description')).to_contain_text('Extra user case: 1/1')
 job=page.request.get(base+'/api/run/'+rid).json();assert job['result']['additional_case_passed']==1 and 'request_id' not in job
 row=[e['data']['results'][0] for e in job['events'] if e['kind']=='candidate' and e['data']['stage']=='additional-user-case'][0]
 assert row['actual']['reported']=='REJECTED' and row['actual']['remaining']==31 and row['actual']['calls']==2 and row['actual']['reservations']==0
 with page.expect_download() as d:page.click('#download')
 dest=qa/'v3-mcp-custom-evidence.zip';d.value.save_as(str(dest))
 with tempfile.TemporaryDirectory() as tmp:
  zipfile.ZipFile(dest).extractall(tmp);out=subprocess.check_output([sys.executable,tmp+'/verify_bundle.py'],text=True);print('offline MCP bundle:',out,flush=True)
 page.screenshot(path=str(qa/'v3-custom-desktop.png'),full_page=True)
 for bad in [{'stock':True,'quantity':1,'repeat':False},{'stock':-1,'quantity':1,'repeat':False},{'stock':1,'quantity':1.5,'repeat':False},{'stock':1,'quantity':1,'repeat':False,'url':'https://example.com'}]:
  assert page.request.post(base+'/api/run',data={'release':'M01','custom':bad}).status==400
 # Verify independent HTTP evidence export as well.
 r=page.request.post(base+'/api/run',data={'release':'R00'});assert r.ok;r_id=r.json()['id']
 for _ in range(100):
  h=page.request.get(base+'/api/run/'+r_id).json()
  if h['status']!='running':break
  time.sleep(.2)
 assert h['result']['decision']=='VERIFIED'
 zipped=page.request.get(base+'/api/run/'+r_id+'/evidence');assert zipped.ok
 path=qa/'v3-http-control-evidence.zip';path.write_bytes(zipped.body())
 with tempfile.TemporaryDirectory() as tmp:
  zipfile.ZipFile(path).extractall(tmp);out=subprocess.check_output([sys.executable,tmp+'/verify_bundle.py'],text=True);print('offline HTTP bundle:',out,flush=True)
 assert not issues,issues
 for w in (360,768):
  m=b.new_page(viewport={'width':w,'height':900},reduced_motion='reduce');m.goto(base+'/#workspace');expect(m.locator('#release')).to_have_value('M01');m.locator('#custom-case summary').click();assert m.evaluate('()=>document.documentElement.scrollWidth<=innerWidth');m.screenshot(path=str(qa/f'v3-custom-{w}.png'),full_page=True);m.close()
 print('PASS: lost response after accepted request, idempotent replay, mismatched payload blocked, duplicate independent job denied, stranger sees home, reload resumes, fresh unseen custom case, malformed inputs, independent bundle extraction, phone/tablet layout; no page errors.',flush=True)
 b.close()
