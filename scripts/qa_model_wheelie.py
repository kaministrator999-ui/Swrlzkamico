"""Modeling wheelie browser acceptance checks. Call after the actual starter is open.
Use the existing sandboxed OVH browser runner; no authentication or network changes.
"""
def verify_model_wheelie(page, shot):
    launcher=page.locator('#seModelWheelLaunch')
    wheel=page.locator('#seModelWheel')
    launcher.wait_for(state='visible')
    launcher.click()
    wheel.wait_for(state='visible')
    page.wait_for_function("!!document.querySelector('#seModelWheel .sw-dragon-body')?.getAttribute('d')")
    shot('model-wheelie-open')
    def category(name):
        before=page.evaluate("window.SWYRL_ENGINE_PROGRESSIVE_TOOLS_474.inspect()")
        wheel.locator('[data-family="'+name+'"]').click()
        after=page.evaluate("window.SWYRL_ENGINE_PROGRESSIVE_TOOLS_474.inspect()")
        assert before==after, f'{name}: browsing changed the native modeling state'
    def visible_targets_do_not_overlap():
        return page.evaluate("""()=>{const a=[...document.querySelectorAll('#seModelWheel button')].filter(b=>b.getClientRects().length).map(b=>({n:b.textContent.trim(),r:b.getBoundingClientRect()}));return a.flatMap((x,i)=>a.slice(i+1).filter(y=>Math.min(x.r.right,y.r.right)-Math.max(x.r.left,y.r.left)>1&&Math.min(x.r.bottom,y.r.bottom)-Math.max(x.r.top,y.r.top)>1).map(y=>[x.n,y.n]))}""")
    for name in ('Meshes','Transform','Sculpt','Lasso','Topology','Face','Appearance','Motion','References'):
        category(name)
        overlaps=visible_targets_do_not_overlap()
        assert not overlaps, f'{name} overlapping hit targets: {overlaps}'
        assert wheel.locator('.se-wheel-tool').count()>0, f'{name} has no native tools'
        if name in ('Transform','Sculpt','Appearance'):
            shot('model-wheelie-'+name.lower())
    category('Sculpt')
    wheel.locator('.se-wheel-page').click()
    shot('model-wheelie-sculpt-page2')
    category('Transform')
    # The real selected starter may not have a selected part, so use native availability.
    tested=[]
    for name in ('Move','Rotate','Scale'):
        target=wheel.get_by_role('button',name=name,exact=True)
        if target.is_enabled():
            target.click()
            page.wait_for_function("document.getElementById('seModelWheel').hidden")
            assert page.locator('#se320ModelTransform [data-se320-transform="'+name.lower()+'"]').get_attribute('aria-pressed')=='true'
            tested.append(name)
            launcher.click()
            wheel.wait_for(state='visible')
            category('Transform')
    assert len(tested)==3, 'Select an editable mesh and retest every transform: '+repr(tested)
    category('Topology')
    target=wheel.get_by_role('button',name='Extrude',exact=True)
    target.click()
    page.wait_for_function("document.getElementById('seModelWheel').hidden")
    assert page.evaluate("window.SWYRL_ENGINE_PROGRESSIVE_TOOLS_474.inspect().tool")=='Extrude'
    shot('model-wheelie-native-extrude')
    launcher.click()
    wheel.wait_for(state='visible')
    page.keyboard.press('Escape')
    wheel.wait_for(state='hidden')
    assert launcher.get_attribute('aria-expanded')=='false'
    shot('model-wheelie-dismissed')
