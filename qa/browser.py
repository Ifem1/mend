from playwright.sync_api import sync_playwright,expect
import re
import json,time
from pathlib import Path
qa=Path(__file__).resolve().parent
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    issues=[];page.on('pageerror',lambda e:issues.append(str(e)))
    page.goto('http://127.0.0.1:8765');page.locator('#release option').nth(7).wait_for(state='attached',timeout=60000);page.screenshot(path=str(qa/'desktop.png'),full_page=True)
    page.select_option('#release','R06');page.click('#run');expect(page.locator("#status")).to_have_text(re.compile("^(RUNNING|VERIFIED|HOLD)$"),timeout=30000)
    expect(page.locator("#status")).to_have_text(re.compile("^(VERIFIED|HOLD)$"),timeout=180000)
    status=page.locator('#status').inner_text();print('R06',status,page.locator('#description').inner_text(),flush=True);page.screenshot(path=str(qa/'result.png'),full_page=True)
    assert status=='VERIFIED',page.locator('#description').inner_text()
    page.locator('.entry summary').first.click();assert page.locator('.case').first.is_visible()
    with page.expect_download() as d:page.click('#download')
    d.value.save_as(str(qa/'browser-evidence.zip'))
    page.click('button[data-page=runs]');page.get_by_text('Inspect run').first.click();expect(page.locator("#status")).to_have_text("VERIFIED",timeout=30000)
    page.click('button[data-page=guide]');assert page.locator('#guide').is_visible();page.click('button[data-page=workspace]')
    phone=browser.new_page(viewport={'width':360,'height':800},is_mobile=True,device_scale_factor=1,has_touch=True)
    phone.goto('http://127.0.0.1:8765');phone.locator('#release option').nth(7).wait_for(state='attached');assert phone.evaluate('() => document.documentElement.scrollWidth <= innerWidth');phone.screenshot(path=str(qa/'mobile.png'),full_page=True)
    # Fail closed when sponsor evaluator is deliberately unavailable.
    r=page.request.post('http://127.0.0.1:8765/api/run',data={'release':'R00','evaluate':False});assert r.ok
    rid=r.json()['id'];
    for _ in range(40):
        job=page.request.get('http://127.0.0.1:8765/api/run/'+rid).json()
        if job['status']!='running':break
        time.sleep(.2)
    assert job['result']['decision']=='HOLD';assert job['status']=='error';assert not issues,issues
    print('Desktop/mobile navigation, no horizontal overflow, evidence download, and evaluator-off hold PASSED',flush=True)
    phone.close();browser.close()
