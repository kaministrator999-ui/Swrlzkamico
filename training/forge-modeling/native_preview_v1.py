"""Offline native §E candidate renderer. No server endpoint, model execution or live apply.
Usage: blender -b -t 2 -P native_preview_v1.py -- model.json output-dir
Supports indexed topologyMesh only; rejects rather than silently dropping unsupported parts.
"""
import base64
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

MAX_BYTES = 128 * 1024 * 1024
MAX_PAINT = 16 * 1024 * 1024
MAX_VERTICES = 1_000_000
MAX_TRIANGLES = 2_000_000
MAX_DECODED = 1024 * 1024 * 1024
SCHEMA = "swyrl-model-atelier-v1"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def numbers(xs, n):
    return isinstance(xs, list) and len(xs) == n and all(
        type(x) in (float, int) and math.isfinite(x) for x in xs)

def validate(doc):
    require(isinstance(doc, dict) and doc.get("schema") == SCHEMA and
            isinstance(doc.get("parts"), list) and doc["parts"] and "model" not in doc,
            "Expected complete native model document at root")
    ids, vtotal, ttotal = set(), 0, 0
    require(len(doc["parts"]) <= 4096, "part budget")
    for p in doc["parts"]:
        require(isinstance(p, dict) and isinstance(p.get("id"), str) and p["id"] and p["id"] not in ids,
                "invalid or duplicate part ID")
        ids.add(p["id"])
        require(p.get("kind") == "topologyMesh", "unsupported part kind: " + str(p.get("kind")))
        for key, default in (("position",[0,0,0]),("rotation",[0,0,0]),("scale",[1,1,1])):
            require(numbers(p.get(key, default), 3), "invalid transform: " + key)
        require(all(x != 0 for x in p.get("scale",[1,1,1])), "zero scale")
        m = p.get("topologyMesh")
        require(isinstance(m, dict), "missing topologyMesh")
        v, ix, uv = m.get("positions"), m.get("indices"), m.get("uvs")
        require(isinstance(v,list) and len(v) >= 9 and len(v)%3 == 0 and numbers(v,len(v)), "invalid positions")
        n = len(v)//3
        require(isinstance(ix,list) and len(ix)>=3 and len(ix)%3==0 and
                all(type(i) is int and 0<=i<n for i in ix), "invalid triangle indices")
        require(numbers(uv,n*2), "UV cardinality")
        vtotal += n
        ttotal += len(ix)//3
        require(vtotal <= MAX_VERTICES and ttotal <= MAX_TRIANGLES, "geometry budget")
        for a,b,c in zip(ix[::3],ix[1::3],ix[2::3]):
            require(len({a,b,c}) == 3, "repeated triangle index")
        paint = p.get("uvPaintPNG")
        if paint:
            require(isinstance(paint,str) and len(paint)<=MAX_PAINT*4//3+128 and
                    paint.startswith(("data:image/png;base64,","data:image/jpeg;base64,")), "unsupported paint")
    return {"parts":len(ids),"vertices":vtotal,"triangles":ttotal}

def render(path, out):
    import bpy
    from mathutils import Vector, Matrix
    require(path.stat().st_size <= MAX_BYTES, "source budget")
    raw=path.read_bytes()
    doc=json.loads(raw)
    metrics=validate(doc)
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    B=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    images={}
    decoded=0
    objects=[]
    with tempfile.TemporaryDirectory() as td:
        for p in doc["parts"]:
            m=p["topologyMesh"]
            pos=m["positions"]; ix=m["indices"]; uv=m["uvs"]
            mesh=bpy.data.meshes.new(p["id"])
            mesh.from_pydata(list(zip(pos[::3],pos[1::3],pos[2::3])),[],
                             list(zip(ix[::3],ix[1::3],ix[2::3])))
            mesh.update()
            layer=mesh.uv_layers.new(name="UVMap")
            for loop in mesh.loops:
                i=loop.vertex_index*2
                layer.data[loop.index].uv=(uv[i],uv[i+1])
            obj=bpy.data.objects.new(p.get("name") or p["id"],mesh)
            scene.collection.objects.link(obj)
            x,y,z=p.get("rotation",[0,0,0])
            scale=Matrix.Diagonal((*p.get("scale",[1,1,1]),1))
            obj.matrix_world=B @ Matrix.Translation(p.get("position",[0,0,0])) @ Matrix.Rotation(x,4,"X") @ Matrix.Rotation(y,4,"Y") @ Matrix.Rotation(z,4,"Z") @ scale
            mat=bpy.data.materials.new(p["id"])
            mat.use_nodes=True
            bs=mat.node_tree.nodes.get("Principled BSDF")
            color=p.get("color","#ffffff")
            if not isinstance(color,str) or len(color)!=7 or color[0]!="#": color="#ffffff"
            def linear(v): return v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4
            try: rgb=[linear(int(color[i:i+2],16)/255) for i in (1,3,5)]
            except ValueError: rgb=[1,1,1]
            bs.inputs["Base Color"].default_value=(*rgb,1)
            preset=p.get("material")
            rough,metal={"metal":(.33,.60),"silk":(.49,0),"gloss":(.25,0)}.get(preset,(.55,0))
            bs.inputs["Roughness"].default_value=rough
            bs.inputs["Metallic"].default_value=metal
            paint=p.get("uvPaintPNG")
            if paint:
                key=hashlib.sha256(paint.encode()).hexdigest()
                if key not in images:
                    encoded=paint.split(",",1)[1]
                    blob=base64.b64decode(encoded,validate=True)
                    require(len(blob)<=MAX_PAINT,"paint byte budget")
                    # Inspect dimensions before asking Blender to decode.
                    from PIL import Image
                    import io
                    with Image.open(io.BytesIO(blob)) as probe:
                        w,h=probe.size
                        require(probe.format in ("PNG","JPEG") and 0<w<=8192 and 0<h<=8192,"paint dimensions")
                        decoded += w*h*4
                        require(decoded<=MAX_DECODED,"decoded paint budget")
                        probe.verify()
                    ext=".png" if paint.startswith("data:image/png") else ".jpg"
                    f=Path(td)/(key+ext);f.write_bytes(blob)
                    im=bpy.data.images.load(str(f),check_existing=False);im.pack()
                    images[key]=im
                im=images[key]
                for keyname,actual in (("uvPaintSourceW",im.size[0]),("uvPaintSourceH",im.size[1])):
                    if keyname in p: require(p[keyname]==actual,"paint metadata mismatch")
                tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=im
                mat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"])
            if preset in ("emissive","emission"):
                bs.inputs["Emission Color"].default_value=(*rgb,1)
                bs.inputs["Emission Strength"].default_value=1
            obj.data.materials.append(mat)
            for poly in mesh.polygons: poly.use_smooth=True
            objects.append(obj)
        bpy.context.view_layer.update()
        bounds=[obj.matrix_world @ Vector(c) for obj in objects for c in obj.bound_box]
        lo=Vector(tuple(min(v[i] for v in bounds) for i in range(3)))
        hi=Vector(tuple(max(v[i] for v in bounds) for i in range(3)))
        center=(lo+hi)/2
        size=max((hi-lo).length,0.01)
        scene.render.engine="CYCLES";scene.cycles.samples=12
        scene.cycles.use_denoising=True
        scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        scene.world=bpy.data.worlds.new("Studio");scene.world.use_nodes=True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.12,.12,.12,1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value=.45
        def aim(obj,target): obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
        for name,offset,energy in (("key",(2,-3,4),1000),("fill",(-3,-1,2),600),("rim",(1,3,3),900)):
            data=bpy.data.lights.new(name,"AREA");data.energy=energy*size**2;data.shape="DISK";data.size=size*1.5
            light=bpy.data.objects.new(name,data);scene.collection.objects.link(light)
            light.location=center+Vector(offset)*size;aim(light,center)
        camdata=bpy.data.cameras.new("Review");camdata.type="ORTHO";camdata.clip_end=max(1000,size*20)
        cam=bpy.data.objects.new("Review",camdata);scene.collection.objects.link(cam);scene.camera=cam
        rendered=[]
        for name,offset in (("front",(0,-1,0)),("side",(1,0,0)),("rear",(0,1,0)),("three-quarter",(1,-2,.65))):
            cam.location=center+Vector(offset).normalized()*size*3;aim(cam,center)
            inv=cam.rotation_euler.to_matrix().transposed()
            projected=[inv@(v-center) for v in bounds]
            camdata.ortho_scale=max(max(abs(v[0]) for v in projected),max(abs(v[1]) for v in projected))*2.25
            dest=out/(name+".png");scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
            rendered.append({"view":name,"file":dest.name,"sha256":hashlib.sha256(dest.read_bytes()).hexdigest()})
        receipt={"schema":"swrlz-native-preview-v1","candidateSha256":hashlib.sha256(raw).hexdigest(),
                 "metrics":metrics,"decodedRGBA8Estimate":decoded,"views":rendered,"blender":bpy.app.version_string,
                 "visualReview":"pending","forgeVerification":"not_run","materialParity":"approximate"}
        (out/"receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf-8")

if __name__ == "__main__":
    if "--" not in sys.argv: raise SystemExit("Pass model.json output-dir after --")
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=2: raise SystemExit("Expected model.json output-dir")
    render(Path(args[0]).resolve(),Path(args[1]).resolve())
