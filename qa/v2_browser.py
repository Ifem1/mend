from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import re,time,json
qa=Path(__file__).resolve().parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']);page=b.new_page(viewport={'width':1440,'height':1000});issues=[];page.on('pageerror',lambda e:issues.append(str(e)))
 page.goto('http://127.0.0.1:8765');expect(page.locator('#home')).to_be_visible();page.wait_for_timeout(1000);print('webgl rendered',page.locator('#sculpture').get_attribute('class'),flush=True);page.screenshot(path=str(qa/'v2-home-desktop.png'),full_page=True);page.get_by_role('button',name='Open verification lab').click();expect(page.locator('#workspace')).to_be_visible();expect(page.locator('#release')).to_have_value('M01');assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth');page.screenshot(path=str(qa/'v2-workspace.png'),full_page=True)
 page.click('#run');expect(page.locator('#status')).to_have_text(re.compile('RUNNING|VERIFIED|HOLD'),timeout=60000)
 # Actual simultaneous request while live job running must not start a second operation.
 conflict=page.request.post('http://127.0.0.1:8765/api/run',data={'release':'R06'});assert conflict.status==409,conflict.status
 page.reload();expect(page.locator('#workspace')).to_be_visible();expect(page.locator('#status')).to_have_text(re.compile('RUNNING|VERIFIED'),timeout=60000);expect(page.locator('#status')).to_have_text('VERIFIED',timeout=200000);expect(page.locator('#heldout')).to_have_text('8/8');expect(page.locator('#comparison')).to_contain_text('0/8');expect(page.locator('#comparison')).to_contain_text('8/8');print('MCP browser live verified',page.locator('#description').inner_text(),flush=True)
 page.locator('#lab').screenshot(path=str(qa/'v2-mcp-result.png'));page.locator('.entry summary').first.click();expect(page.locator('.case').first).to_be_visible();with_receipt=page.locator('.case').nth(1);expect(with_receipt).to_contain_text('CONFIRMED');expect(with_receipt).to_contain_text('REJECTED');page.locator('.entry summary').first.click()
 with page.expect_download() as d:page.click('#download')
 d.value.save_as(str(qa/'v2-mcp-browser-evidence.zip'))
 page.click('button[data-page=runs]');row=page.locator('.history-row').filter(has_text='Real MCP SDK migration').first;row.get_by_role('button',name='Inspect run').click();expect(page.locator('#status')).to_have_text('VERIFIED');page.click('button[data-page=guide]');expect(page.locator('#guide')).to_be_visible()
 bad=page.request.post('http://127.0.0.1:8765/api/run',data={'release':'bogus'});assert bad.status==400
 csrf=page.request.post('http://127.0.0.1:8765/api/run',headers={'Origin':'https://evil.example'},data={'release':'M01'});assert csrf.status==403
 wrong_type=page.request.post('http://127.0.0.1:8765/api/run',headers={'Content-Type':'text/plain'},data='{}');assert wrong_type.status==415
 off=page.request.post('http://127.0.0.1:8765/api/run',data={'release':'M01','evaluate':False});assert off.ok;rid=off.json()['id']
 for _ in range(40):
  job=page.request.get('http://127.0.0.1:8765/api/run/'+rid).json()
  if job['status']!='running':break
  time.sleep(.2)
 assert job['result']['decision']=='HOLD';assert not issues,issues;print('API contention, reload, invalid input, cross-origin, wrong content-type, evaluator-off checks PASS',flush=True)
 for width,height,name in [(360,800,'mobile'),(768,1024,'tablet')]:
  t=b.new_page(viewport={'width':width,'height':height},reduced_motion='reduce');t.goto('http://127.0.0.1:8765');expect(t.locator('#home')).to_be_visible();assert t.evaluate('() => document.documentElement.scrollWidth <= innerWidth');t.screenshot(path=str(qa/f'v2-home-{name}.png'),full_page=True);t.get_by_role('button',name='Open verification lab').click();expect(t.locator('#workspace')).to_be_visible();assert t.evaluate('() => document.documentElement.scrollWidth <= innerWidth');t.click('button[data-page=runs]');row=t.locator('.history-row').filter(has_text='Real MCP SDK migration').filter(has_text='VERIFIED').first;row.get_by_role('button',name='Inspect run').click();expect(t.locator('#status')).to_have_text('VERIFIED');assert t.evaluate('() => document.documentElement.scrollWidth <= innerWidth');t.locator('#lab').screenshot(path=str(qa/f'v2-result-{name}.png'));print(name,'PASS',flush=True);t.close()
 b.close()
