"""Browser fixture: validates wheel UI and adapter only, not the actual engine."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
import os
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js'
OUT=Path(os.environ.get('WHEEL_QA_OUT','wheelie-fixture-evidence'))
OUT.mkdir(exist_ok=True,parents=True)
HTML="""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{background:#172034;color:white;font:14px system-ui;margin:0}button{font:inherit}#modelAtelierPanel{height:90vh;padding:8px}.atelier-head{display:flex;gap:8px}#se474ToolFlyout{display:none}</style></head><body><section id="modelAtelierPanel" data-se496-studio="model"><header class="atelier-head"><strong>Model Studio fixture</strong></header><div id="se474ToolFlyout"></div><div id="se474SpecificModes"><button>Settings</button></div><div id="se320ModelTransform"><button data-se320-transform="move" aria-pressed="false">Move</button><button data-se320-transform="rotate" aria-pressed="false">Rotate</button><button data-se320-transform="scale" aria-pressed="false">Scale</button></div></section><script>
const groups={Meshes:['Select part','Duplicate mesh'],Lasso:['Lasso select','Box select'],Face:['Face selection','Face tools'],Appearance:['Surface paint','Material editor'],Motion:['Motion settings'],References:['Reference image']};
const ops=[['extrude','Extrude'],['inset','Inset'],['subdivide','Subdivide'],['splitEdge','Split edge'],['solidify','Solidify'],['deleteFaces','Delete faces'],['fillHole','Fill hole'],['repairNormals','Repair normals']];
const state={family:'Meshes',tool:'Select part',preview:false,changes:0};
window.fixtureState=state;
window.SWYRL_E_CONTEXT={groups:()=>groups};
window.SWYRL_ENGINE_MODEL_WORKSHOP={inspect:()=>({preview:{active:state.preview}})};
function render(){let host=document.querySelector('#se474ToolFlyout');host.replaceChildren();let list=['Sculpt','Topology'].includes(state.family)?ops:(groups[state.family]||[]).map(n=>['native',n]);for(let [kind,name] of list){let b=document.createElement('button');b.textContent=name;b.dataset.se474Kind='tool';b.dataset.se474Value=name;b.dataset.se474ToolType=kind;host.append(b)}}
window.SWYRL_ENGINE_PROGRESSIVE_TOOLS_474={inspect:()=>({...state}),chooseFamily(f){state.family=f;state.tool='';state.changes++;render()},chooseTool(name,kind){if(!state.preview&&[...document.querySelectorAll('#se474ToolFlyout button')].some(b=>b.dataset.se474Value===name&&b.dataset.se474ToolType===kind)){state.tool=name;state.changes++}}};
document.querySelectorAll('[data-se320-transform]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-se320-transform]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));state.changes++});
render();
</script></body></html>"""
def test(browser,label,w,h):
    page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=w<700,is_mobile=w<700)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(HTML)
    page.add_script_tag(path=str(SOURCE))
    launch=page.locator('#seModelWheelLaunch'); wheel=page.locator('#seModelWheel')
    launch.click()
    wheel.wait_for(state='visible')
    page.wait_for_timeout(350)
    before=page.evaluate('fixtureState.changes')
    def category(name):
        wheel.locator('[data-family="'+name+'"]').click()
        assert page.evaluate('fixtureState.changes')==before,'Browsing mutated native state'
        assert wheel.locator('.se-wheel-tool').count()>0
    for name in ('Meshes','Transform','Sculpt','Lasso','Topology','Face','Appearance','Motion','References'):
        category(name)
        overlaps=page.evaluate("""()=>{const a=[...document.querySelectorAll('#seModelWheel button')].filter(b=>b.getClientRects().length).map(b=>({n:b.textContent,r:b.getBoundingClientRect()}));return a.flatMap((x,i)=>a.slice(i+1).filter(y=>Math.min(x.r.right,y.r.right)-Math.max(x.r.left,y.r.left)>1&&Math.min(x.r.bottom,y.r.bottom)-Math.max(x.r.top,y.r.top)>1).map(y=>[x.n,y.n]))}""")
        assert not overlaps,(label,name,overlaps)
    category('Sculpt')
    wheel.locator('.se-wheel-page').click()
    assert wheel.locator('.se-wheel-tool').filter(has_text='Repair normals').count()==1
    page.screenshot(path=str(OUT/(label+'-sculpt.png')))
    category('Transform')
    page.screenshot(path=str(OUT/(label+'-transform.png')))
    wheel.get_by_role('button',name='Rotate',exact=True).click()
    wheel.wait_for(state='hidden')
    assert page.locator('[data-se320-transform="rotate"]').get_attribute('aria-pressed')=='true'
    before=page.evaluate('fixtureState.changes')
    launch.click();category('Topology')
    page.evaluate('fixtureState.preview=true')
    wheel.get_by_role('button',name='Extrude',exact=True).click()
    assert wheel.is_visible() and page.evaluate('fixtureState.changes')==before
    page.evaluate('fixtureState.preview=false')
    wheel.get_by_role('button',name='Extrude',exact=True).click()
    wheel.wait_for(state='hidden')
    assert page.evaluate('fixtureState.tool')=='Extrude'
    launch.click();wheel.wait_for(state='visible');page.keyboard.press('Escape');wheel.wait_for(state='hidden')
    launch.click();wheel.wait_for(state='visible');page.evaluate("document.querySelector('#modelAtelierPanel').dataset.se496Studio='rig'");wheel.wait_for(state='hidden');launch.wait_for(state='hidden')
    page.evaluate("document.querySelector('#modelAtelierPanel').dataset.se496Studio='model'");launch.wait_for(state='visible')
    assert not errors,errors
    page.close()
    return {'profile':label,'viewport':[w,h],'ok':True}
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        try:results=[test(browser,*p) for p in [('desktop',2560,1440),('mobile',412,915),('landscape',740,360),('narrow',320,640)]]
        finally:browser.close()
    (OUT/'receipt.json').write_text(json.dumps({'fixtureOnly':True,'results':results},indent=2))
    print(json.dumps(results))
