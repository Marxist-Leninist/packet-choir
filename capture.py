"""Generate screen captures of the real app in its healthy, fault, and recovery states."""
import os, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

output=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/packet-demo')
output.mkdir(exist_ok=True,parents=True)
process=subprocess.Popen([sys.executable,'-u','choir.py','--port','0'],stdout=subprocess.PIPE,text=True)
try:
    port=process.stdout.readline().strip().rsplit(':',1)[1]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or '/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1280,'height':720})
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.add_init_script("""{
           const start = OscillatorNode.prototype.start;
           window.played = [];
           OscillatorNode.prototype.start = function(...args) {
             window.played.push(this.frequency.value);
             return start.apply(this,args);
           };
        }""")
        page.goto(f'http://127.0.0.1:{port}')
        expect(page.locator('.voice.healthy')).to_have_count(3)
        page.get_by_role('button',name='Enable sound').click()
        expect(page.get_by_role('button',name='Mute sound')).to_be_visible()
        page.wait_for_function('() => window.played.length >= 3')
        page.screenshot(path=str(output/'healthy.png'))
        page.get_by_role('button',name='Rehearse a failure').click()
        expect(page.locator('.voice.slow')).to_have_count(1)
        expect(page.locator('.voice.offline')).to_have_count(1)
        page.evaluate('window.played.length=0')
        page.wait_for_function('() => window.played.length >= 2')
        assert all(abs(v-130.81)>1 for v in page.evaluate('window.played')), 'Offline voice sounded'
        assert any(abs(v-219.75)<1 for v in page.evaluate('window.played')), 'Slow voice did not drop pitch'
        page.screenshot(path=str(output/'fault.png'))
        expect(page.locator('.voice.healthy')).to_have_count(3,timeout=18000)
        page.screenshot(path=str(output/'recovered.png'))
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        assert not errors, errors
        browser.close()
        print('Chromium: UI, sound enable, healthy chord, lowered pitch, muted voice, recovery and 390px layout passed.')
finally:
    process.terminate()
    process.wait(timeout=5)
