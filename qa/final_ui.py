from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import re,os
qa=Path(__file__).resolve().parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/tmp/chromium'),args=['--no-sandbox'])
 for width,height,name in [(1440,1000,'desktop'),(360,800,'mobile'),(768,1024,'tablet')]:
  page=b.new_page(viewport={'width':width,'height':height});errs=[];page.on('pageerror',lambda x:errs.append(str(x)))
  page.goto('http://127.0.0.1:8765');page.locator('#release option').nth(7).wait_for(state='attached')
  assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth')
  page.screenshot(path=str(qa/f'{name}-first-look.png'),full_page=True)
  page.locator('.hero-link').click();assert page.locator('#lab').is_visible()
  page.click('button[data-page=runs]');row=page.locator('.history-row').filter(has_text='VERIFIED').first;row.get_by_role('button',name='Inspect run').click();expect(page.locator('#status')).to_have_text('VERIFIED')
  expect(page.locator('#comparison')).to_contain_text('First AI suggestion');expect(page.locator('#comparison')).to_contain_text('0/3');expect(page.locator('#comparison')).to_contain_text('3/3')
  page.locator('.entry summary').first.click();assert page.locator('.case').first.is_visible();assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth');page.locator('.entry summary').first.click()
  page.locator('#lab').screenshot(path=str(qa/f'{name}-verified.png'))
  page.click('button[data-page=guide]');assert page.locator('#guide').is_visible();assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth')
  assert not errs,errs;print(name,'PASS',flush=True);page.close()
 b.close()
