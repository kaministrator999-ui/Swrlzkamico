#!/usr/bin/env python3
"""Build the exact Three.js version already requested by §E for offline §C capture.
No runtime npm dependency, no server network access, no engine source mutation.
"""
import hashlib,json,subprocess,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"training/forge-modeling"
VERSION="0.169.0"
ESBUILD="0.25.12"
def main():
    with tempfile.TemporaryDirectory(prefix="swrlz-native-vendor-") as tmp:
        p=Path(tmp)
        (p/"package.json").write_text(json.dumps({"private":True,"type":"module","dependencies":{"three":VERSION,"esbuild":ESBUILD}}))
        subprocess.run(["npm","install","--ignore-scripts","--no-audit","--no-fund"],cwd=p,check=True,timeout=120)
        lock=json.loads((p/"package-lock.json").read_text())
        for name,version in (("three",VERSION),("esbuild",ESBUILD)):
            row=lock["packages"]["node_modules/"+name]
            assert row["version"]==version and row["integrity"].startswith("sha512-")
        (p/"entry.mjs").write_text("export * from 'three';\nexport {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';\nexport {TransformControls} from 'three/examples/jsm/controls/TransformControls.js';\n")
        subprocess.run([str(p/"node_modules/.bin/esbuild"),str(p/"entry.mjs"),"--bundle","--format=esm","--platform=browser","--target=es2022","--minify","--metafile="+str(p/"meta.json"),"--outfile="+str(p/"vendor.mjs")],cwd=p,check=True,timeout=90)
        meta=json.loads((p/"meta.json").read_text())
        assert all(not row.get("imports") for row in meta["outputs"].values())
        assert all(any(path.endswith(name) for path in meta["inputs"]) for name in ("three.module.js","OrbitControls.js","TransformControls.js"))
        license=(p/"node_modules/three/LICENSE").read_text()
        assert "MIT License" in license and "*/" not in license
        data=("/* Three.js "+VERSION+"\n"+license+"\n*/\n").encode()+(p/"vendor.mjs").read_bytes()
        assert 100000<len(data)<4*1024*1024
        test=p/"vendor.mjs";test.write_bytes(data)
        subprocess.run(["node","--check",str(test)],check=True,timeout=20)
        subprocess.run(["node","--input-type=module","-e","import assert from 'node:assert/strict';import * as v from './vendor.mjs';assert.equal(v.REVISION,'169');for(const k of ['WebGLRenderer','Scene','OrbitControls','TransformControls'])assert.equal(typeof v[k],'function');"],cwd=p,check=True,timeout=20)
        receipt={"schema":"swrlz-native-three-vendor-v1","version":VERSION,"esbuildVersion":ESBUILD,
                 "threeIntegrity":lock["packages"]["node_modules/three"]["integrity"],
                 "esbuildIntegrity":lock["packages"]["node_modules/esbuild"]["integrity"],
                 "bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
        (OUT/"native_three_vendor.mjs").write_bytes(data)
        (OUT/"native_three_vendor.json").write_text(json.dumps(receipt,indent=2)+"\n")
        print("SWRLZ_NATIVE_VENDOR_VERIFIED",json.dumps(receipt),flush=True)
if __name__=="__main__":main()
