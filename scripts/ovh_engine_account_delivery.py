#!/usr/bin/env python3
"""Strict delivery-only OVH account connection; preserve sealed engine lineage."""
import hashlib,json,re,subprocess,sys
from pathlib import Path

R=Path(".deploy/engine-runtime/payload")
U=Path(".deploy/engine-uv/payload")
MODULE="swrlz-engine-v11.552.js"
BASE_MODULE="f4a6d0c1d7710710aeb377263feef4b856d09c088cd88ace2f3dee7bb904660b"
BASE_HTML="fd21bf0526571c7cc7b2772d934bf676291fa6ddc0c4371543f34a099fa47005"
CHAT="https://swrlz-chat.duckdns.org:8443"
ENGINE="https://swrlz-engine.duckdns.org"
OLD_CHAT="https://kamiloki-swyrlz.hf.space"

def meta(raw):return {"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}
def once(s,old,new):
    if s.count(old)!=1:raise ValueError("Unexpected unique anchor: "+old[:100])
    return s.replace(old,new,1)
def sub_once(s,pattern,replace,label):
    out,n=re.subn(pattern,replace,s,count=0)
    if n!=1:raise ValueError(f"{label}: expected one anchor, got {n}")
    return out

def patch_module(raw, expected_sha=BASE_MODULE):
    assert meta(raw)["sha256"]==expected_sha
    s=raw.decode("utf-8")
    if not re.search(r'CHAT_ORIGIN=["\']'+re.escape(OLD_CHAT)+r'["\']',s):
        raise ValueError("Missing original Chat authority")
    # Native account module has both the iframe origin and direct prewarm URL.
    count=s.count(OLD_CHAT)
    assert 2<=count<=32,count
    s=s.replace(OLD_CHAT,CHAT)
    s=sub_once(s,r'ALLOWED_PARENTS=new Set\(\[["\']https://kamiloki-swrlz-forge-moba\.static\.hf\.space["\'],["\']https://kamiloki-swrlz-forge-moba\.hf\.space["\']\]\)',
        'ALLOWED_PARENTS=new Set(["'+ENGINE+'"])',"credentialed parent origin")
    # Replace only the known v11.177 code-first sign-in function. Preserve
    # every adjacent native save/load/scene handler and the bound popup listener.
    spans=[]
    for match in re.finditer(r'async function signIn\(\)\{',s):
        a=match.start()
        b=s.find("async function saveCloud()",a)
        if a<b<a+5500 and all(x in s[a:b] for x in ("se177Prepared","se177ResetPrepared","account.signIn","Continue to Google")):
            spans.append((a,b))
    if len(spans)!=1:raise ValueError("Native Chat signIn span count "+str(len(spans)))
    a,b=spans[0]
    old=s[a:b]
    if not all(x in old for x in ("se177Prepared","se177ResetPrepared","account.signIn","Continue to Google")):
        raise ValueError("Unexpected old sign-in function")
    # The following function boundary is strict; no unrelated functions may
    # be removed. Inspect the matched source in CI on drift.
    if re.search(r'(?:async )?function [A-Za-z_$][\w$]*\(',old[len("async function signIn(){"):]):
        raise ValueError("Unexpected additional function in sign-in span")
    new="""async function signIn(){
      const report=(message,problem=false)=>{setStatus(message,problem);if(typeof se536Status==="function")se536Status(message,problem);};
      if(!ready){report("Connecting to §C account service. Try again when connected.",true);return;}
      se177ResetPrepared();
      popup=window.open("about:blank","seChatAccountConnect","popup,width=520,height=700");
      if(!popup){report("Allow the Google sign-in popup and try again.",true);return;}
      try{
        const result=await rpc("account.signIn");
        const url=new URL(result.loginUrl,CHAT_ORIGIN);
        if(url.origin!==CHAT_ORIGIN||url.pathname!=="/forge/login"||
          !/^[a-f0-9]{32}$/.test(result.pairId||"")||
          url.searchParams.get("pairId")!==result.pairId)throw Error("INVALID_LOGIN_URL");
        popupPair=result.pairId;popup.location.href=url.href;
        report("Complete Google sign-in, then Connect to §E. No code required.");
      }catch(error){popup?.close();popup=null;popupPair=null;report("Google sign-in could not start: "+summaryName(error.message),true);}
    }
    """
    s=s[:a]+new+s[b:]
    n=s.count("signIn:()=>se536PrepareLogin()")
    if n==1:s=s.replace("signIn:()=>se536PrepareLogin()","signIn:()=>signIn()",1)
    elif n==0 and s.count("signIn:()=>signIn()")==1:pass
    else:raise ValueError("Native startup login bridge anchor drift")
    assert "OVH_SHARED_ACCOUNT" not in s
    s=s.replace(new,"/* OVH_SHARED_ACCOUNT */"+new,1)
    print("SWRLZ_ENGINE_ACCOUNT_PATCH_OK",count,"retired chat references replaced")
    return s.encode("utf-8")

def main():
    m=json.loads((R/"manifest.json").read_text())
    assert m["qaOnly"] is False and m["assets"][MODULE]["sha256"]==BASE_MODULE
    assert m["assets"]["modeler.html"]["sha256"]==BASE_HTML
    for rel,rec in m["assets"].items():
        assert meta((R/"overlay"/rel).read_bytes())==rec,rel
    up=U/"manifest.json";u=json.loads(up.read_text())
    u["assets"]={**u["assets"],**u.pop("unchangedAssets",{})}
    assert u["assets"]==m["requiredStarterAssets"]
    for rel,rec in u["assets"].items():
        assert meta((U/"overlay"/rel).read_bytes())=={k:rec[k] for k in ("bytes","sha256")}
    up.write_text(json.dumps(u,indent=2)+"\n")
    p=R/"overlay"/MODULE
    patched=patch_module(p.read_bytes())
    p.write_bytes(patched);m["assets"][MODULE]=meta(patched)
    # Account UI is unchanged unless the Google button is used. Keep legacy
    # recovery elements hidden; they do not block normal login.
    m["priorBrowserReceipt"]=m["browserReceipt"];m["qaOnly"]=True
    m["browserReceipt"]={"realStarterCard":False,"errors":["Account bridge browser QA pending"]}
    m["accountBridge"]={"baselineModule":BASE_MODULE,"chatOrigin":CHAT,"engineOrigin":ENGINE,
      "requiresManualCode":False,"backendRun":46574822316,"nativeEditorAuthority":False,
      "cloudProjectStorageVerified":False}
    m["sourceCommit"]=sys.argv[1];m["browserRun"]=int(sys.argv[2])
    (R/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    print("SWRLZ_ENGINE_ACCOUNT_CANDIDATE",json.dumps(m["assets"][MODULE]))

if __name__=="__main__":main()
