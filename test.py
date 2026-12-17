"""Browser regression tests. Run with python test.py."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
    page=browser.new_page(viewport={'width':1400, 'height':950},reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(Path(__file__).with_name('index.html').resolve().as_uri())
    page.set_default_timeout(3000)
    assert page.inner_text('#good')=='14'
    assert page.inner_text('#bad')=='4'
    if os.environ.get('PREVIEW'):
        from PIL import Image
        from io import BytesIO
        Image.open(BytesIO(page.screenshot())).save('preview.webp',quality=92)
    page.click('#branch')
    page.fill('#limit','3000')
    page.click('#apply')
    assert page.inner_text('#bad')=='3'
    assert '1 route changed' in page.inner_text('#status')
    page.click('#run')
    assert '0 routes changed' in page.inner_text('#status')
    page.click('#validate')
    assert page.locator('#records tr').count()==1
    assert 'Skipped' in page.inner_text('#trace')
    page.click('#source')
    page.fill('#csv','wrong,headers')
    page.click('#apply')
    assert page.inner_text('#error')
    text='order_id,customer,amount,payment\r\na,"Test, Inc.",3000.00,paid\r\nb,Test,2999.99,paid\r\nc,Test,0.01,unpaid\r\nd,Test,10,paid\r\nd,Test,5,paid\r\ne,<img src=x>,0.001,paid'
    page.set_input_files('#file',{'name':'orders.csv','mimeType':'text/csv','buffer':text.encode()})
    page.click('#apply')
    assert page.inner_text('#good')=='1'
    assert page.locator('img').count()==0
    page.click('#edit')
    page.select_option('#policy','all')
    page.click('#apply')
    assert page.inner_text('#good')=='2'
    page.click('#review')
    assert page.locator('#records tr').count()==4
    with page.expect_download() as download:
        page.click('#export')
    data=json.loads(download.value.path().read_text())
    assert len(data['orders'])==6
    assert data['orders'][0]['customer']=='Test, Inc.'
    assert data['orders'][0]['route']=='Review'
    assert data['orders'][1]['route']=='Dispatch'
    assert data['orders'][3]['errors']==['Duplicate order ID']
    assert data['orders'][4]['errors']==['Duplicate order ID']
    assert data['orders'][5]['value'] is None
    page.reload()
    for width in (320,390,768,1024,1400):
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    browser.close()
    print('Relay browser checks passed')
