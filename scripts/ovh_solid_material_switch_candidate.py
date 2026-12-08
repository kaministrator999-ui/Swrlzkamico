#!/usr/bin/env python3
"""Build a review-only OVH §E Solid/Material fast-switch candidate.
Preserves the sealed baseline and original texture bytes. No deploy credentials.
"""
import hashlib, json, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.deploy/engine-runtime/payload'
JS='swrlz-engine-v11.552.js'

def rec(raw):
    return {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}

def once(s, old, new):
    if s.count(old)!=1:
        raise ValueError('Unexpected source anchor: '+old[:100])
    return s.replace(old,new,1)

def patch(s):
    # Use the existing topology-preview presentation-only path. Retain the
    # normal rebuild for other display modes and the special Synthia PBR path.
    s=once(s,
        'if(atelierViewGlobal===next)return true;atelierViewGlobal=next;atelierViewOverrides.clear();const isPreview=inspect().previewActive;if(isPreview){',
        'if(atelierViewGlobal===next&&!atelierViewOverrides.size)return true;const se612Reuse=["solid","shaded"].includes(atelierViewGlobal)&&["solid","shaded"].includes(next)&&!se594GetState().enabled&&modelRoot2.children.every(m=>!m?.isMesh||!m.userData?.atelierId||!!m.userData.se455OriginalMaterial);atelierViewGlobal=next;atelierViewOverrides.clear();const isPreview=inspect().previewActive;if(isPreview||se612Reuse){')
    s=once(s,
        'if(typeof renderPreview==="function")renderPreview()}else{atelierViewRebuild()}status2("Viewport "+next+',
        'atelierHDDirty=true;if(typeof renderPreview==="function")renderPreview()}else{atelierViewRebuild()}status2("Viewport "+next+')
    # The original native dropdown must also reach the authoritative bridge.
    s=once(s,
        'if(!atelierViewModes.includes(mode))return;if(scope==="selected"){',
        'if(!atelierViewModes.includes(mode))return;if(scope!=="selected"&&["solid","shaded"].includes(mode)&&["solid","shaded"].includes(atelierViewGlobal)&&window.SWYRL_ENGINE_MODEL_VIEW){window.SWYRL_ENGINE_MODEL_VIEW.setMode(mode);atelierViewportControlsRefresh();return}if(scope==="selected"){')
    # On genuine model replacement, include the authored UV material hidden
    # behind Solid mode. Dispose each texture at most once. Do not dispose
    # shared HD materials or resources owned by another subsystem.
    s=once(s,
        'wipeModel=function(){if(modelRoot2)for(const mesh of modelRoot2.children){const mats=Array.isArray(mesh.material)?mesh.material:[mesh.material];for(const mat2 of mats)if(mat2?.userData?.se336PaintTexture)mat2.map?.dispose()}return se336BaseWipe.apply(this,arguments)};',
        'wipeModel=function(){const maps=new Set(),detached=new Set();if(modelRoot2)for(const mesh of modelRoot2.children){const current=Array.isArray(mesh.material)?mesh.material:[mesh.material],original=mesh.userData?.se455OriginalMaterial,mats=new Set([...current,original]);for(const mat2 of mats)if(mat2?.userData?.se336PaintTexture&&mat2.map?.isTexture)maps.add(mat2.map);if(original?.userData?.se336PaintTexture&&!original.userData.atelierHDMaterial&&!current.includes(original))detached.add(original)}for(const map of maps)map.dispose();for(const mat of detached)mat.dispose();return se336BaseWipe.apply(this,arguments)};')
    return s

TEST=r"""
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const s=fs.readFileSync(process.argv[1],'utf8');
const start=s.indexOf('function setMode2(next){'),end=s.indexOf('function setCamera(view2){',start);
assert(start>=0&&end>start);
const ctx=vm.createContext({});
vm.runInContext('let rebuilds=0,refreshes=0,atelierHDDirty=false,atelierCameraInterior2=false,atelierViewGlobal="solid";const atelierViewOverrides=new Map();const allowed=new Set(["solid","shaded","wireframe"]);const base={map:{id:1},userData:{}};const geo={};let disposed=0;const clone=()=>({userData:{atelierViewportClone:true},dispose(){disposed++}});const mesh={isMesh:true,geometry:geo,material:clone(),userData:{atelierId:"a",se455OriginalMaterial:base},children:[],remove(){}};const modelRoot2={children:[mesh]};const partById2=()=>({id:"a"});const se594GetState=()=>({enabled:false});const inspect=()=>({previewActive:false});const status2=()=>{};const atelierViewRebuild=()=>rebuilds++;const renderPreview=()=>refreshes++;const atelierViewModeApply2=(m)=>{m.material=atelierViewGlobal==="solid"?clone():base};'+s.slice(start,end)+ ';globalThis.test=()=>{for(let i=0;i<10;i++){setMode2("shaded");if(mesh.material!==base||mesh.geometry!==geo)throw Error("identity lost");setMode2("solid");if(mesh.geometry!==geo)throw Error("geometry changed")}return{rebuilds,refreshes,disposed,dirty:atelierHDDirty};}',ctx);
const result=ctx.test();assert.equal(result.rebuilds,0);assert.equal(result.refreshes,20);assert.equal(result.disposed,10);assert.equal(result.dirty,true);console.log('SOLID_MATERIAL_SWITCH_MOCK_PASS');
"""

def build(dest):
    m=json.loads((R/'manifest.json').read_text())
    assert not m['qaOnly'] and m['browserReceipt']['realStarterCard'], 'Require sealed baseline'
    for rel,meta in m['assets'].items():
        raw=(R/'overlay'/rel).read_bytes()
        assert rec(raw)==meta,rel
        if rel==JS:
            raw=patch(raw.decode()).encode()
        p=dest/'overlay'/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(raw)
        m['assets'][rel]=rec(raw)
    js=dest/'overlay'/JS
    # Bundle is ESM. Verify syntax on a temporary .mjs copy.
    check=dest/'syntax-check.mjs'
    check.write_bytes(js.read_bytes())
    try:
        subprocess.run(['node','--check',str(check)],check=True)
        subprocess.run(['node','-e',TEST,str(js)],check=True)
    finally:
        check.unlink(missing_ok=True)
    m['priorBrowserReceipt']=m['browserReceipt']
    m.pop('capturePlan',None)
    m['qaOnly']=True
    m['browserReceipt']={'realStarterCard':False,'errors':['Browser verification pending']}
    m['solidMaterialSwitch']={'schema':'swrlz-solid-material-fast-switch-v1','sourceGeometryUnchanged':True,'visualApproval':False}
    (dest/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: ovh_solid_material_switch_candidate.py OUTPUT_DIRECTORY')
    dest=Path(sys.argv[1]).resolve()
    if dest==R.resolve() or dest.is_relative_to(R.resolve()):raise SystemExit('Use isolated output directory')
    dest.mkdir(parents=True,exist_ok=True)
    build(dest)
