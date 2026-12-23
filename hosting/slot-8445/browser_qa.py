#!/usr/bin/env python3
"""Read-only browser acceptance against actual loopback dashboard; publish masked screenshots only."""
import base64, json, os, sys, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
ORIGIN='http://127.0.0.1:8768'
def main():
    assert os.geteuid()!=0
    subprocess.run([sys.executable,str(Path(__file__).with_name("test_owner_control.py"))],check=True,timeout=20)
    receipts=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,args=['--disable-dev-shm-usage','--disable-background-networking'],timeout=20000)
        try:
            for label,width,height in [('desktop',1440,1050),('mobile',412,915)]:
                ctx=browser.new_context(viewport={'width':width,'height':height},device_scale_factor=1,is_mobile=label=='mobile',has_touch=label=='mobile',service_workers='block')
                ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(ORIGIN+'/') and r.request.method=='GET' else r.abort())
                page=ctx.new_page(); errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)[:200]))
                page.goto(ORIGIN+'/',wait_until='domcontentloaded',timeout=20000)
                page.locator('#connection.good').wait_for(state='visible',timeout=20000)
                page.locator('#overviewSummary dd').nth(3).wait_for(state='visible',timeout=20000)
                page.locator('#refresh:not([disabled])').wait_for(state='visible',timeout=20000)
                for seconds in (86400,604800,300):
                    with page.expect_response(lambda r:r.url.endswith('/api/history?seconds='+str(seconds)) and r.status==200,timeout=15000):
                        page.locator('[data-range="'+str(seconds)+'"]').click()
                    assert page.locator('[data-range="'+str(seconds)+'"]').get_attribute('aria-pressed')=='true'
                with page.expect_response(lambda r:r.url.endswith('/api/metrics') and r.status==200,timeout=15000):
                    page.locator('#refresh').click()
                page.locator('#refresh:not([disabled])').wait_for(state='visible',timeout=20000)
                page.locator('#connection.good').wait_for(state='visible',timeout=20000)
                layout=page.locator('html').evaluate("(node)=>({width:node.clientWidth,scroll:node.scrollWidth,cores:node.querySelectorAll('#cores .coreItem').length,panels:node.querySelectorAll('article').length})")
                assert layout['scroll']<=layout['width']+1 and layout['panels']>=10 and not errors
                assert page.locator('.radial').count()==3
                expected={'health':'#services','hardware':'#cores .coreItem','workload':'#workloads','release':'#releaseInfo','overview':'#metrics'}
                for target,selector in expected.items():
                    page.locator('nav a[href="#'+target+'"]').click()
                    assert page.locator('nav a[href="#'+target+'"]').get_attribute('aria-current')=='page'
                    assert page.locator('.opsView:visible').count()==1
                    assert page.locator('#view-'+target).is_visible()
                    page.locator(selector).first.wait_for(state='visible',timeout=10000)
                    for other in expected:
                        if other!=target: assert not page.locator('#view-'+other).is_visible()
                    if target=="release":
                        # Real endpoint contract, even if GitHub is rate-limiting.
                        resp=ctx.request.get(ORIGIN+"/api/deployments",timeout=8000)
                        assert resp.ok and resp.json()["state"] in ("loading","live","stale","unavailable")
                        assert isinstance(resp.json()["runs"],list)
                        # Synthetic feed verifies actual browser rendering without exposing live records.
                        page.locator("#deploymentCounts dd").first.wait_for(state="visible",timeout=15000)
                        page.route("**/api/deployments",lambda route:route.fulfill(json={"state":"live","fetched_at":__import__("time").time(),"runs":[{"id":123,"name":"Synthetic workflow","component":"§C","status":"in_progress","sha":"123456789abc","jobs":[{"name":"QA","steps":[{"name":"Compile","status":"completed"},{"name":"Browser","status":"in_progress"}]}]}]}))
                        page.locator('[data-nav="release"]').first.click()
                        page.locator('#deploymentRuns .deploymentTitle',has_text="Synthetic workflow").wait_for(state="visible",timeout=15000)
                        assert page.locator('#deploymentRuns progress').get_attribute('value')=="1"
                        assert page.locator('#deploymentRuns .deploymentTitle').get_attribute('href').endswith('/123')
                        page.unroute("**/api/deployments")
                        assert not errors
                        print("SWRLZ_DEPLOYMENT_MONITOR_BROWSER_OK "+label,flush=True)
                    if target=="workload":
                        control=ctx.request.get(ORIGIN+"/api/control/status",timeout=8000)
                        assert control.ok and control.json()["service"]=="swrlz-inference.service"
                        page.locator("#controlStatus dd").first.wait_for(state="visible",timeout=10000)
                        assert page.locator("#controlRestart").is_visible()
                        assert page.locator("#controlToken").get_attribute("type")=="password"
                        if not control.json()["configured"]:
                            assert page.locator("#controlRestart").is_disabled()
                        print("SWRLZ_OWNER_CONTROL_BROWSER_OK "+label,flush=True)
                        assert "30B Coder" in page.locator("#workloads").inner_text()
                        assert "4B Vision" in page.locator("#workloads").inner_text()
                        assert "Shared inference slot" in page.locator("#runtime").inner_text()
                        assert "Last vision · first token" in page.locator("#runtime").inner_text()
                        shot=page.screenshot(type="jpeg",quality=55,full_page=True,mask=[page.locator("#workloads b,#runtime dd,#updated,#connection")],mask_color="#35435c",timeout=20000)
                        assert len(shot)<300000
                        print("SWRLZ_WORKLOAD_MASKED_"+label.upper()+" "+base64.b64encode(shot).decode(),flush=True)
                    dimensions=page.locator('html').evaluate("(n)=>({width:n.clientWidth,scroll:n.scrollWidth,y:window.scrollY})")
                    assert dimensions['scroll']<=dimensions['width']+1 and dimensions['y']<=1
                page.go_back()
                page.locator('#view-release').wait_for(state='visible',timeout=10000)
                page.go_forward()
                page.locator('#view-overview').wait_for(state='visible',timeout=10000)
                page.locator('a[data-nav="health"]').last.click()
                page.locator('#view-health').wait_for(state='visible',timeout=10000)
                page.locator('#peaks dd').nth(3).wait_for(state='visible',timeout=10000)
                page.locator('nav a[data-nav="overview"]').click()
                page.locator('#view-overview').wait_for(state='visible',timeout=10000)
                # Public workflow logs must never expose private telemetry values.
                mask=page.locator('#cpu,#ram,#disk,#uptime,#cpuNote,#ramNote,#diskNote,#load,#specs dd,#extra dd,#services b,#cores strong,#cores .meter,#alerts,#peaks dd,#workloads b,#runtime dd,#updated,#chart,.cards .meter,#connection,#releaseInfo dd,#overviewSummary dd')
                shot=page.screenshot(type='jpeg',quality=48,full_page=True,mask=[mask],mask_color='#35435c',timeout=20000)
                assert len(shot)<300000
                print('SWRLZ_DASHBOARD_MASKED_'+label.upper()+' '+base64.b64encode(shot).decode(),flush=True)
                receipts.append({'profile':label,'width':width,'horizontalOverflow':False,'rangeControls':True,'refresh':True,'navigation':True,'exclusiveViews':5,'browserBackForward':True,'radialGauges':3,'pageErrors':len(errors)})
                ctx.close()
        finally: browser.close()
    print('SWRLZ_DASHBOARD_BROWSER_OK '+json.dumps(receipts),flush=True)
if __name__=='__main__': main()

