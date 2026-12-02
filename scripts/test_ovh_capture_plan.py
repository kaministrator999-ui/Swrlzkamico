"""Controller policy tests; no browser, credentials or server connection."""
import copy, importlib.util, json, sys, types
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.modules['playwright']=types.ModuleType('playwright')
stub=types.ModuleType('playwright.sync_api');stub.sync_playwright=None
sys.modules['playwright.sync_api']=stub
spec=importlib.util.spec_from_file_location('capture',root/'scripts/ovh_engine_browser_qa.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
plan=json.loads((root/'.deploy/engine-browser/plan.json').read_text())
assert mod.validate_capture_plan(plan)==plan
assert len(mod.plan_digest(plan))==64
def reject(change):
    p=copy.deepcopy(plan);change(p)
    try:mod.validate_capture_plan(p)
    except (RuntimeError,TypeError):return
    raise AssertionError('Unsafe plan accepted')
reject(lambda p:p.update(schema='unknown'))
reject(lambda p:p.update(fixture='https://example.com'))
reject(lambda p:p.update(steps=[]))
reject(lambda p:p['steps'].append(p['steps'][0]))
reject(lambda p:p['steps'][0]['actions'][0].update(op='evaluate',value='alert(1)'))
reject(lambda p:p['steps'][0]['actions'][0].update(op='shell'))
reject(lambda p:p['steps'][0]['actions'][0].update(selector='div >> xpath=//*'))
reject(lambda p:p['steps'][0]['actions'][0].update(op='press',key='Control+O'))
# Exercise the enlarged source limits and retain a bounded plan budget.
def large_plan(op, size):
    return {'schema':mod.PLAN_SCHEMA,'name':'large-model','fixture':'startup','steps':[{'name':'source','actions':[{'op':op,'selector':'#source','value':'x'*size}]}]}
for op in ('fill','value','text'):
    assert mod.validate_capture_plan(large_plan(op,mod.PLAN_MODEL_TEXT_LIMIT))
    reject(lambda p,op=op:p['steps'][0]['actions'][0].update(op=op,value='x'*(mod.PLAN_MODEL_TEXT_LIMIT+1)))
reject(lambda p:p['steps'][0]['actions'][0].update(op='attribute',attribute='data-value',value='x'*501))
def oversized_plan(p):
    p.update(large_plan('value',mod.PLAN_MODEL_TEXT_LIMIT))
    p['steps']=[{'name':f'large-{i}','actions':[{'op':'value','selector':'#source','value':'x'*mod.PLAN_MODEL_TEXT_LIMIT}]} for i in range(5)]
reject(oversized_plan)
reject(lambda p:p['steps'][0]['actions'][0].update(op='attribute',attribute='src',value='x'))
class Locator:
    def wait_for(self,state,timeout):
        if state=='hidden':raise RuntimeError('Expected hidden state not observed')
class Page:
    def locator(self,s):
        assert s.startswith('css=')
        return Locator()
test={'schema':mod.PLAN_SCHEMA,'name':'mock','fixture':'startup','steps':[
    {'name':'visible','actions':[{'op':'visible','selector':'#a'}]},
    {'name':'hidden','actions':[{'op':'hidden','selector':'#a'}]},
    {'name':'missing-image','actions':[{'op':'visible','selector':'#a'}]}]}
def shot(name):
    if 'missing-image' in name:raise RuntimeError('Image capture failed')
    return name+'.jpg'
rows=mod.run_capture_plan(Page(),shot,mod.validate_capture_plan(test))
assert [r['status'] for r in rows]==['SUCCESS','FAILED','FAILED']
assert rows[0]['screenshot']=='01-SUCCESS-visible.jpg'
assert rows[1]['screenshot']=='02-FAILED-hidden.jpg' and rows[1]['reason']
assert rows[2]['screenshot'] is None and rows[2]['captureError']
assert all(r['visualReview']=='PENDING' for r in rows)
print('CAPTURE_PLAN_POLICY_AND_EVIDENCE_TESTS_OK')
