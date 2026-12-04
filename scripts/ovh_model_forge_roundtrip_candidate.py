#!/usr/bin/env python3
"""Build a review-only Model Forge overlay from the exact current sealed runtime.
No deployment, no credential use, no modification of the live tree.
"""
import ast,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.deploy/engine-runtime/payload'
BASE='557e7256623fad54033b174492126aa9962cb551'
def once(text,anchor,replacement):
    if text.count(anchor)!=1:raise ValueError('Unexpected source anchor: '+anchor[:100])
    return text.replace(anchor,replacement,1)
def rec(data):return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
RENDER="""window.SWYRL_ENGINE_MODEL_FORGE_RENDER=Object.freeze({
validate:data=>Array.isArray(data?.parts)&&data.parts.length<=MODEL_ATELIER_LIMIT&&data.parts.every(checkPart),
ids:()=>modelRoot2?.children.filter(o=>o.isMesh&&o.userData?.atelierId).map(o=>o.userData.atelierId)||[]
});
const seForgeRenderBase=renderParts;renderParts=function(...args){const result=seForgeRenderBase.apply(this,args);window.dispatchEvent(new Event('swyrl-forge-native-edit'));return result;};"""
NATIVE="""const seForgeTokens=new WeakMap();let seForgeSequence=0;
const seForgeActive=()=>active==="modeler"?(usingScratch()?readDraft():currentProject?.kind==="model-atelier"?currentProject.modelAtelier:null):null;
const seForgeToken=doc=>{if(!seForgeTokens.has(doc))seForgeTokens.set(doc,++seForgeSequence);return seForgeTokens.get(doc)};
const seForgePreserved=(expected,actual)=>Array.isArray(expected)?Array.isArray(actual)&&expected.length===actual.length&&expected.every((v,i)=>seForgePreserved(v,actual[i])):expected&&typeof expected==='object'?actual&&typeof actual==='object'&&!Array.isArray(actual)&&Object.keys(expected).every(k=>Object.hasOwn(actual,k)&&seForgePreserved(expected[k],actual[k])):Object.is(expected,actual);
window.SWYRL_ENGINE_MODEL_FORGE_NATIVE=Object.freeze({
identity(){const doc=seForgeActive();return doc?seForgeToken(doc):null},
snapshot(){const doc=seForgeActive();return doc?{token:seForgeToken(doc),document:structuredClone(doc)}:null},
replace(data,token,expected){
 const previous=seForgeActive();
 if(!previous||seForgeToken(previous)!==token||JSON.stringify(previous)!==expected)return{ok:false,reason:"Active model changed; Load again."};
 if(window.SWYRL_ENGINE_MODEL_WORKSHOP?.inspect?.()?.preview?.active)return{ok:false,reason:"Finish the active preview first."};
 if(playing||simulating)return{ok:false,reason:"Stop Play or Simulate first."};
 try{
  if(!validDraft(data)||!window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate(data))return{ok:false,reason:"Native model validation rejected the source."};
 }catch(e){return{ok:false,reason:"Invalid native model: "+String(e.message||e)}}
 // Identical complete source needs no geometry disposal, tessellation or redraw.
 const expectedIds=data.parts.map(p=>p.id).sort();
 const beforeIds=window.SWYRL_ENGINE_MODEL_FORGE_RENDER.ids().sort();
 if(seForgePreserved(data,previous)&&seForgePreserved(previous,data)&&JSON.stringify(beforeIds)===JSON.stringify(expectedIds))return{ok:true,parts:expectedIds.length,unchanged:true};
 const next=structuredClone(data),isScratch=usingScratch();
 const install=doc=>{if(isScratch)scratch=doc;else currentProject.modelAtelier=doc;ModelAtelier.syncProject();renderTabs()};
 try{
  install(next);
  const rendered=window.SWYRL_ENGINE_MODEL_FORGE_RENDER.ids().sort();
  if(JSON.stringify(rendered)!==JSON.stringify(expectedIds))throw Error("Rendered model IDs do not match the source document.");
  if(!seForgePreserved(data,seForgeActive()))throw Error("Native document changed or removed supplied source values.");
  if(isScratch){draftChanged=true;flushDraft()}else markDirty();
  return{ok:true,parts:expectedIds.length};
 }catch(e){try{install(previous)}catch(rollback){return{ok:false,reason:"Native rollback failed: "+String(rollback.message||rollback)}}return{ok:false,reason:String(e.message||e)}}
}
});"""

# Scoped runtime overlay; retain the sealed base and all unrelated native validation.
LARGE_TEXTURE_EDITS = [
    ("part.uvPaintPNG.length<=7e6", "part.uvPaintPNG.length<=96*1024*1024"),
    ("const SE472_TEXTURE_SIZES=Object.freeze([0,4096,2048,1024,512,256]);const SE472_SOURCE_LIMIT=5e6;", "const SE472_TEXTURE_SIZES=Object.freeze([0,8192,4096,2048,1024,512,256]);const SE472_SOURCE_LIMIT=64*1024*1024;"),
    ("part[key]>4096))return false}if(part.uvPaintSourceBytes", "part[key]>8192))return false}if(part.uvPaintSourceBytes"),
    ("Choose a PNG or JPEG up to 5 MB. No image will be silently resized.", "Choose a PNG or JPEG up to 64 MiB. No image will be silently resized."),
    ("if(!w||!h||w>4096||h>4096)throw Error(\"This editor supports textures up to 4096", "if(!w||!h||w>8192||h>8192)throw Error(\"This editor supports textures up to 8192"),
    ("4096. The original has not been modified.", "8192. The original has not been modified."),
    ("if(source.length>7e6)throw Error(\"Original texture exceeds the supported save envelope.", "if(source.length>96*1024*1024)throw Error(\"Original texture exceeds the supported save envelope."),
    ("<option value=\"0\">Original (full resolution)</option><option value=\"4096\">", "<option value=\"0\">Original (full resolution)</option><option value=\"8192\">Up to 8192</option><option value=\"4096\">"),
]
def large_texture_runtime(text):
    for old,new in LARGE_TEXTURE_EDITS:
        # A later round-trip candidate can inherit an already published limit.
        if text.count(old)==1 and text.count(new)==0:
            text=once(text,old,new)
        elif text.count(old)!=0 or text.count(new)!=1:
            raise ValueError('Unexpected large-texture source anchor: '+old[:100])
    return text

def build(dest):
    manifest=json.loads((R/'manifest.json').read_text())
    assert not manifest['qaOnly'] and manifest['browserReceipt']['realStarterCard']
    for rel,meta in manifest['assets'].items():
        raw=(R/'overlay'/rel).read_bytes()
        assert rec(raw)==meta,rel
    prior=manifest.get('modelForgeRoundtrip',{}).get('publishedSource')
    old=subprocess.check_output(['git','show',(prior or BASE)+':projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js']).decode()
    old_constants={}
    if prior:
        old_builder=subprocess.check_output(['git','show',prior+':scripts/ovh_model_forge_roundtrip_candidate.py']).decode()
        old_constants={node.targets[0].id:ast.literal_eval(node.value) for node in ast.parse(old_builder).body if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('RENDER','NATIVE')}
    wheel=(ROOT/'projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js').read_text()
    assert '</script' not in wheel.lower()
    marker='<script id="seModelWheelieCandidate">'
    for rel,meta in manifest['assets'].items():
        raw=(R/'overlay'/rel).read_bytes()
        if rel in ('index.html','modeler.html'):
            text=raw.decode()
            text=once(text,marker+old+'</script>',marker+wheel+'</script>')
            raw=text.encode()
        elif rel=='swrlz-engine-v11.552.js':
            text=raw.decode()
            old_blank='const blank=()=>{const base=typeof MODEL_ATELIER_CANONICAL_PROJECT!=="undefined"?structuredClone(MODEL_ATELIER_CANONICAL_PROJECT?.project?.modelAtelier||{}):{};return{...base,schema:"swyrl-model-atelier-v1",parts:[],editedAt:"local",name:"Untitled model"}};'
            new_blank='const blank=()=>({schema:"swyrl-model-atelier-v1",name:"Untitled model",parts:[],meshGroups:[],references:[],poseFrames:[],poseNeutral:{},editedAt:"local"});'
            if prior:
                assert text.count(new_blank)==1
                text=once(text,old_constants['RENDER'],RENDER)
                text=once(text,old_constants['NATIVE'],NATIVE)
            else:
                text=once(text,old_blank,new_blank)
                anchor='function modelSnapshot(){return JSON.stringify(model())}'
                text=once(text,anchor,RENDER+anchor)
                anchor='window.SWYRL_ENGINE_WORKSPACES=controller;'
                text=once(text,anchor,anchor+NATIVE)
                anchor='function renderTabs(){'
                text=once(text,anchor,anchor+"queueMicrotask(()=>window.dispatchEvent(new Event('swyrl-forge-scene-change')));")
            text=large_texture_runtime(text)
            raw=text.encode()
        p=dest/'overlay'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        manifest['assets'][rel]=rec(raw)
    manifest['priorBrowserReceipt']=manifest['browserReceipt']
    manifest.pop('capturePlan',None)
    manifest['qaOnly']=True
    manifest['browserReceipt']={'realStarterCard':False,'errors':['Feature-specific Chromium capture pending']}
    manifest['modelForgeRoundtrip']={'schema':'swrlz-feature-evidence-v1','visualApproval':False}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: ovh_model_forge_roundtrip_candidate.py OUTPUT_DIRECTORY')
    dest=Path(sys.argv[1]).resolve()
    if dest==R.resolve() or dest.is_relative_to(R.resolve()):raise SystemExit('Build to an isolated output directory')
    dest.mkdir(parents=True,exist_ok=True)
    build(dest)
