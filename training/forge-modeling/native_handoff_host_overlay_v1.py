"""Build the handoff host overlay from exact reviewed source anchors.

No direct deployment. The sealed host must be published through its normal
release path after real authenticated Chromium acceptance.
"""
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SEALED=ROOT/".deploy/engine-runtime/payload/overlay/swrlz-engine-v11.552.js"

def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("NATIVE_HOST_SOURCE_DRIFT: "+old[:100])
    return source.replace(old,new,1)

def patch_host(source):
    # Native workspace closure owns the authoritative scratch flags.
    anchor="identity(){const doc=seForgeActive();return doc?seForgeToken(doc):null},"
    state="""handoffState(){
 const doc=seForgeActive();if(!doc)return null;
 const allowed=new Set(["schema","name","parts","meshGroups","references","poseFrames","poseNeutral","editedAt"]);
 const workshop=window.SWYRL_ENGINE_MODEL_WORKSHOP?.inspect?.();
 return {schema:"swrlz-native-handoff-v1",token:seForgeToken(doc),
 empty:doc.schema==="swyrl-model-atelier-v1"&&Array.isArray(doc.parts)&&doc.parts.length===0&&
 Object.keys(doc).every(k=>allowed.has(k))&&["meshGroups","references","poseFrames"].every(k=>Array.isArray(doc[k])&&doc[k].length===0)&&
 !!doc.poseNeutral&&Object.keys(doc.poseNeutral).length===0,
 clean:!dirty&&(!usingScratch()||(!draftChanged&&!writeFailure)),
 busy:!!(transitioning||transactionBefore||historyLock||document.querySelector('[aria-busy="true"]#seModelForgeDialog')),
 preview:!workshop||!!workshop.preview?.active};
},"""
    source=once(source,anchor,anchor+"\n"+state)
    anchor="const sampledRows=workspace===\"model-atelier\"?value.meshes:value.actors;"
    source=once(source,anchor,"if(workspace===\"model-atelier\")value.nativeModelHandoff=window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.handoffState?.()||null;"+anchor)
    anchor="function validateOperation(op,ctx){"
    helper=(HERE/"native_handoff_host_v1.js").read_text(encoding="utf-8")
    source=once(source,anchor,helper+"\n"+anchor+'if(op?.op==="native_model.place_empty")return seNativeHandoffValidate(op,ctx);')
    anchor='for(const op of taken.operations)validateOperation(op,before);'
    source=once(source,anchor,'if(taken.operations.length!==1&&taken.operations.some(op=>op?.op==="native_model.place_empty"))throw Error("NATIVE_MODEL_SINGLE_OPERATION_REQUIRED");'+anchor)
    anchor='op.op==="project.create"?await se175Create(op,active,before):execute(op)'
    source=once(source,anchor,'op.op==="native_model.place_empty"?await seNativeHandoffApply(op,before,()=>isVisible()&&lease===active&&Date.now()<deadline&&JSON.stringify(context())===JSON.stringify(before)):op.op==="project.create"?await se175Create(op,active,before):execute(op)')
    anchor='if(!failed&&taken.operations[0]?.op==="project.create"){'
    source=once(source,anchor,'if(!failed&&taken.operations[0]?.op==="native_model.place_empty"){revoke("Model placed. Reconnect on your next message.");setStatus("Native model placed and verified. Save explicitly to retain project changes.")}else '+anchor)
    return source

def selftest():
    from native_handoff_bridge_v1 import patch_embed_runtime
    patch_embed_runtime((ROOT/"infra/account-storage/postgres/forge_embed_runtime.py").read_text())
    text=SEALED.read_text(encoding="utf-8")
    result=patch_host(text)
    assert result!=text and result.count("function seNativeHandoffApply(")==1
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/"runtime.mjs";f.write_text(result,encoding="utf-8")
        subprocess.run(["node","--check",str(f)],check=True)
    print("SWRLZ_NATIVE_HANDOFF_SOURCE_OVERLAY_OK")

if __name__=="__main__":
    selftest()
