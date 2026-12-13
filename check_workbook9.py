"""Optional local Chromium test. No remote system and no vendor workbook."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    result=dict(version=browser.version,checks=[])
    for width in [390,1024]:
        page=browser.new_page(viewport={'width':width,'height':980},offline=True)
        page.goto(Path('evidence/workbook9.html').resolve().as_uri())
        for k,want in [('R',-150000),('F',600000),('R,F',None),('',None),('D',312500)]:
            page.select_option('#policy',value=k)
            actual=page.locator('#answer').inner_text()
            assert ('Hold' in actual if want==None else ('£'+format(abs(want),',') in actual and ('-' in actual)==(want<0)))
            assert page.locator('#detail tr').count()==(0 if want is None else 4)
            result['checks'].append([width,k,actual])
        page.click('summary')
        assert '450,000' in page.locator('#bad').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.evaluate("pick(['D'],facts.concat(facts))===null && pick(['R'],facts.filter(r=>r.state==='rise'))===null")
        page.screenshot(path='../view%d.png'%width,full_page=True)
        page.close()
    browser.close()
Path('evidence/workbook9_checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
