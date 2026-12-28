"""Revise the exact previous native document, never regenerate a fresh base.
Only bounded typed edits in this first revision lane. Prior packets remain
immutable in their existing owner/thread chat history.
"""
import base64
import bisect
import copy
import gzip
import hashlib
import io
import json
import re
import zlib
from swrlz_native_geometry import validate

REFERENCE=re.compile(r"\b(?:it|this|that|same|previous|current|existing|blade[s]?|sword|cube|crystal|model|render|grip|guard|pommel|eclipse sovereign)\b",re.I)
ACTION=re.compile(r"^\s*(?:(?:please|can you|could you|would you|now|just|then)\s+){0,4}(?:make|add|remove|extend|shorten|enlarge|shrink|move|rotate|replace|widen|broaden|thicken|change|recolou?r|colou?r|paint|turn|set|dye|resize|scale|narrow|soften|sharpen|smooth|taper|improve|refine|revise|adjust|render|rerender|re-render|continue|keep working|try again|fix)\b",re.I)
NEW=re.compile(r"\b(?:new|another|different|from scratch|start over)\b",re.I)
UNRELATED=re.compile(r"\b(?:github|repository|deploy|code|script|function|api|website|song|lyrics|music)\b",re.I)
COLORS={"red":"#b83039","blue":"#416bd9","purple":"#9746e8","green":"#2aab73","gold":"#c7a050","silver":"#c4d0e2","black":"#171822","white":"#e9e6df"}

def render_command(prompt):
    """Leading explicit mode; return None for ordinary chat, '' for empty mode."""
    if not isinstance(prompt,str):return None
    match=re.match(r"^\s*@render(?=$|\s|:)(?:\s*:\s*|\s*)",prompt,re.I)
    return prompt[match.end():].strip() if match else None

def guided_continuation(prompt):
    if not isinstance(prompt,str) or len(prompt)>16000:return False
    first=prompt.split("\n",1)[0]
    if UNRELATED.search(first) or NEW.search(first):return False
    # Require a named modeling task. Generic requests beginning with
    # "continue" must not redirect unrelated conversations into authoring.
    if re.match(r"^\s*(?:please\s+)?(?:continue|keep going)[, :—-]+(?:focus(?:ing)? on|refin(?:e|ing)|improv(?:e|ing)|adjust(?:ing)?|fix(?:ing)?|work(?:ing)? on|widen(?:ing)?|lengthen(?:ing)?|shorten(?:ing)?)\s+(?:(?:her|his|the|its|both|my|this|that|our|their|front|lower|upper|side|left|right|back)\s+){0,3}(?:cape|cloak|drape|tabard|cloth|shoulders?|pauldrons?|armou?r|gauntlets?|boots?|greaves?|neck|face|hair|silhouette|proportions?|mesh|geometry|model|hip plates?|tassets?|bracers?)\b",first,re.I):
        return True
    return bool(re.match(r"^\s*(?:please\s+)?(?:continue\s+(?:refining|editing|improving|working\s+on)|refine|improve|revise)\s+(?:the\s+)?(?:existing|previous|current|same)\b[^.!?\n]{0,140}\b(?:model|geometry|mesh|asset)\b",first,re.I)) and not UNRELATED.search(first)

def modeling_continuation(prompt):
    if not isinstance(prompt,str):return False
    return guided_continuation(prompt) or bool(re.fullmatch(r"\s*(?:please\s+)?(?:continue|try again|keep working|keep going|keep refining|keep improving|continue refining|continue improving)(?:\s*[,;]?\s*(?:continue|refining|improving|the model|where you left off|from where you left off|where we left off))*\s*[.!]?\s*",prompt.split("\n",1)[0],re.I))

def revision_request(prompt):
    if modeling_continuation(prompt):return True
    if not isinstance(prompt,str) or len(prompt)>2000 or NEW.search(prompt) or UNRELATED.search(prompt):
        return False
    return bool(ACTION.search(prompt) and (REFERENCE.search(prompt) or re.fullmatch(r"\s*(?:continue|try again|keep working)\s*[.!]?\s*",prompt,re.I)))

def last_packet(history):
    # The caller must provide server-resolved messages for the current thread.
    from swrlz_native_job import PACKET_START, PACKET_END, packet_from_output
    if not isinstance(history,list):return None
    for row in reversed(history[-40:]):
        if not isinstance(row,dict) or row.get("role")!="assistant":continue
        text=row.get("text") or row.get("content")
        if not isinstance(text,str):continue
        if "swrlz-local-model:" in text and re.search(r"^swrlz-local-model:[a-f0-9]{32}$",text,re.M):return None
        if PACKET_START not in text:continue
        start=text.rfind(PACKET_START)+len(PACKET_START)
        end=text.find(PACKET_END,start)
        if end<0 or end-start>2600000:raise ValueError("PRIOR_ARTIFACT_INCOMPLETE")
        packet=packet_from_output(text[start:end].encode())
        packet.pop("_pendingEdit",None)  # Never accept transient scope from stored JSON.
        packet.pop("_animalSideEdit",None)
        return packet
    return None

def source_document(packet):
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(packet["modelGzip"],validate=True))) as stream:
        raw=stream.read(9000001)
    if len(raw)>9000000 or hashlib.sha256(raw).hexdigest()!=packet["geometry"]["sha256"]:
        raise ValueError("PRIOR_ARTIFACT_HASH")
    doc=json.loads(raw)
    validate(doc)
    return doc

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def plan(prompt,doc):
    s=prompt.lower()
    if re.fullmatch(r"\s*(?:please\s+)?(?:re-?render|render)(?:\s+(?:it|the same model|the model|this model|again|the same render)){1,3}\s*[.!]?\s*",s):
        return {"op":"rerender"}
    # Never silently apply only one piece of a compound instruction.
    if re.search(r"\b(?:and|also|then|but)\b",s):
        raise ValueError("MULTIPLE_CHANGES_UNSUPPORTED")
    if re.search(r"\bblades?\b",s) and re.search(r"\b(?:wider|widen|broaden|broader)\b",s):
        if not any(p["group"]=="Blade" for p in doc["parts"]):raise ValueError("TARGET_NOT_FOUND")
        numbers=re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|percent)",s)
        factor=1+float(numbers[0])/100 if len(numbers)==1 else 1.25
        if len(numbers)>1 or not 1.05<=factor<=1.6:raise ValueError("WIDTH_OUT_OF_RANGE")
        return {"op":"blade_width","factor":factor}
    color=[v for k,v in COLORS.items() if re.search(r"\b"+k+r"\b",s)]
    hexes=re.findall(r"#[a-f0-9]{6}\b",s)
    if hexes:color=hexes
    targets=[g for g in ("Blade","Crystal","Handle","Guard","Pommel","Cube") if re.search(r"\b"+g.lower()+r"s?\b",s)]
    if not targets and re.search(r"\bgrip\b",s):targets=["Handle"]
    if len(color)==1 and len(targets)==1 and re.search(r"\b(?:make|change|recolor|color|colour)\b",s):
        group=targets[0]
        if not any(p["group"]==group for p in doc["parts"]):raise ValueError("TARGET_NOT_FOUND")
        return {"op":"color","group":group,"color":color[0]}
    raise ValueError("REVISION_NOT_SUPPORTED")

def apply(doc,edit):
    result=copy.deepcopy(doc)
    if edit["op"]=="color":
        for p in result["parts"]:
            if p["group"]==edit["group"]:p["color"]=edit["color"]
    elif edit["op"]=="blade_width":
        # Derive each blade's existing centerline from its actual surface rings.
        # Apply the same continuous mapping to silver, obsidian and inlay.
        for side in ("left","right"):
            parts=[p for p in result["parts"] if p["group"]=="Blade" and p["id"].startswith(side+"-")]
            surface=[p for p in parts if p["id"].endswith(("-obsidian","-silver-edge"))]
            if not surface:raise ValueError("BLADE_SURFACE_MISSING")
            rings={}
            for p in surface:
                xyz=p["topologyMesh"]["positions"]
                for x,y,z in zip(xyz[::3],xyz[1::3],xyz[2::3]):
                    rings.setdefault(y,[]).append(x)
            ys=sorted(rings)
            cs=[(min(rings[y])+max(rings[y]))/2 for y in ys]
            def center(y):
                i=bisect.bisect_left(ys,y)
                if i==0:return cs[0]
                if i==len(ys):return cs[-1]
                return cs[i-1]+(cs[i]-cs[i-1])*(y-ys[i-1])/(ys[i]-ys[i-1])
            for p in parts:
                xyz=p["topologyMesh"]["positions"]
                for i in range(0,len(xyz),3):
                    c=center(xyz[i+1])
                    xyz[i]=round(c+(xyz[i]-c)*edit["factor"],5)
    elif edit["op"]!="rerender":raise ValueError("UNKNOWN_REVISION")
    stats,raw=validate(result)
    old={p["id"]:digest(p) for p in doc["parts"]}
    new={p["id"]:digest(p) for p in result["parts"]}
    if old.keys()!=new.keys():raise ValueError("PART_IDENTITY_CHANGED")
    changed=sorted(k for k in old if old[k]!=new[k])
    return result,stats,raw,changed

def prepare(packet,prompt):
    doc=source_document(packet)
    edit=plan(prompt,doc)
    next_doc,stats,raw,changed=apply(doc,edit)
    parent=packet["geometry"]["sha256"]
    previous=packet.get("lineage",{})
    revision=previous.get("revision",1)
    if type(revision) is not int or not 1<=revision<10000:raise ValueError("REVISION_NUMBER")
    lineage={"revision":revision+1,"parentSha256":parent,"operation":edit,"changedPartIds":changed,"preservedParts":len(doc["parts"])-len(changed)}
    return raw,stats,lineage


# A fixed subset of unambiguous edits to known character-builder IDs. No
# matching against generated prose, untrusted part names, or another thread.
_PAIRS={"bracer":"bracer","greave":"greave","boot":"boot","eye":"eye",
        "pauldron":"pauldron","cuff":"cuff","brow":"brow","eyebrow":"brow",
        "glove":"hand fingers","shoulder plate":"pauldron lames","hip panel":"panel"}
_ASSEMBLIES={"cape":"mantle-left mantle-right","cloak":"mantle-left mantle-right",
             "scarf":"gorget-rim","cowl":"gorget-rim","ponytail":"hair-ponytail",
             "hair clasp":"hair-clasp","belt":"belt-rim","mask":"mask-guard",
             "breastplate":"torso-cuirass","cuirass":"torso-cuirass","chest plate":"torso-cuirass",
             "chest gem":"heart-gem","lips":"lips","blade":"blade","grip":"grip",
             "fur collar":"gorget-fur","fur mantle":"gorget-fur","fur":"gorget-fur",
             "hip plates":"hip-plates","both hip plates":"hip-plates","hip armor":"hip-plates",
             "tabard":"tabard","front tabard":"tabard","cape panels":"mantle-left mantle-right",
             "both cape panels":"mantle-left mantle-right"}
_ASK="Which side should I change, left, right or both?"
_PRONOUNS=("it","that","them","those")
_ASK_PART="Which part should I change? You can reply with “scarf” or “both boots”, for example."
_ASK_PAIR="Please specify left, right or both for each paired part in that edit."
_MISSING="I couldn’t find that part on this character. Which existing part should I edit?"
_SAME_COLOR="That selection already uses the requested color. I kept the current model."
_SAME_FINISH="That selection already uses the requested material. I kept the current model."
_CUSTOM="That part has custom paint. I kept its texture and the model unchanged."
_CLARIFICATIONS=(_ASK,_ASK_PART,_ASK_PAIR,_MISSING,_SAME_COLOR,_SAME_FINISH,_CUSTOM)
_SIDE_CHOICE=re.compile(r"(?:the )?(left|right|both)(?: one| sides?)?(?: please)?[.!]?",re.I)

def _appearance(prompt):
    if not isinstance(prompt,str) or len(prompt)>240:return
    from native_character_v1 import COLORS
    palette=dict(COLORS,navy="#243455",burgundy="#782945",lavender="#B8A8D9",steel="#9C9CAA")
    text=" ".join(prompt.casefold().split())
    m=re.fullmatch(r"(?:(?:please|can you|could you|would you|now|just|then) ){0,4}"
                   r"(?:make|recolou?r|colou?r|paint|change|turn|set|dye) "
                   r"(?:(?:the )?(?:colou?r|finish) of )?(?:(?:the|her|his|its|their) )?"
                   r"([a-z -]{1,55}?) (?:to )?(#[a-f0-9]{6}|[a-z]+)(?: instead| please)?[.?!]?",text)
    if not m:return
    target,value=m.groups()
    if value in ("metal","metallic","silk","matte","gloss","glossy","emissive"):
        return target,"material",{"metallic":"metal","glossy":"gloss"}.get(value,value)
    if value in palette or value.startswith("#"):
        return target,"recolor",palette.get(value,value.upper())

def _targets(target,by,prior):
    if target in _PRONOUNS:
        # Only a direct, preceding targeted edit identifies the selection.
        # A visual review or bulk geometry pass has no single intended target.
        info=prior.get("lineage")
        op=info.get("operation") if isinstance(info,dict) else None
        selected=op.get("targets") if isinstance(op,dict) and op.get("op")=="scoped_edit" else None
        if (isinstance(selected,list) and 1<=len(selected)<=32 and
                all(isinstance(k,str) and k in by for k in selected)):
            return selected,None
        return None,_ASK_PART
    if target=="hair":
        return [k for k in by if k.startswith("hair-") and k!="hair-clasp"],None
    if target in _ASSEMBLIES:return _ASSEMBLIES[target].split(),None
    side,_,name=target.partition(" ")
    if side not in ("both","left","right"):name=target;side=None
    base=name.removesuffix("s")
    if base in _PAIRS:
        if side is None and name==base:return None,_ASK
        sides=("left","right") if side in ("both",None) else (side,)
        return [stem+"-"+s for s in sides for stem in _PAIRS[base].split()],None
    if target in by:return [target],None
    return None,None

def scoped_edit(prompt,doc,prior):
    """Return (typed program, clarification). Neither means use ordinary inference."""
    by={p["id"]:p for p in doc["parts"]}
    if prior.get("family")!="authored" or not {"torso-cuirass","face","neck-liner"}<=by.keys():
        return None,None
    parsed=prior.get("_pendingEdit") or _appearance(prompt)
    if not parsed:return None,None
    target,action,value=parsed
    ids=[]
    items=target.split(" and ")
    for item in items:
        matches,question=_targets(item,by,prior)
        if question:
            if len(items)>1:
                return None,_ASK_PAIR
            return None,question
        if matches is None:return None,None
        if not matches or not all(k in by for k in matches):
            return None,_MISSING
        ids.extend(matches)
    ids=list(dict.fromkeys(ids))
    field="material" if action=="material" else "color"
    if all(by[k][field].casefold()==value.casefold() for k in ids):
        return None,_SAME_COLOR if action=="recolor" else _SAME_FINISH
    # User-painted maps are authoritative in Material view. Changing only
    # the underlying tint would falsely report a visible recolor.
    if action=="recolor":
        from native_authoring_v1 import procedural_paint
        for k in ids:
            p=by[k]
            if p.get("uvPaintPNG") and p["uvPaintPNG"]!=(procedural_paint(p) or {}).get("uvPaintPNG"):
                return None,_CUSTOM
    return {"ops":[{"op":action,"target":k,field:value} for k in ids]},None

def _scope_reply(history,prompt):
    """Bind a short answer only to the immediately preceding question and asset."""
    if len(prompt)>48:return
    answer=" ".join(prompt.casefold().split())
    rows=history[-6:]
    def message(row,role):
        if not isinstance(row,dict) or row.get("role")!=role:return ""
        value=row.get("text") or row.get("content")
        return value.strip() if isinstance(value,str) and len(value)<=260 else ""
    if rows and message(rows[-1],"user")==prompt.strip():rows=rows[:-1]
    if len(rows)<3:return
    question=message(rows[-1],"assistant")
    from native_animal_edit_v1 import ASK_SIDE, side_reply
    if question==ASK_SIDE:
        request=message(rows[-2],"user")
        full=side_reply(render_command(request) or request,answer)
        if full:
            prior=_prior_for_edit(rows[-3],False,True)
            if prior:return {**prior,"_animalSideEdit":full}
        return
    if question not in (_ASK,_ASK_PART,_MISSING):return
    request=message(rows[-2],"user")
    parsed=_appearance(render_command(request) or request)
    # A first answer can itself be ambiguous, e.g. "it" → "bracer" → "both".
    if question==_ASK and not parsed and len(rows)>=5 and message(rows[-3],"assistant") in (_ASK_PART,_MISSING):
        previous=message(rows[-4],"user")
        parsed=_appearance(render_command(previous) or previous)
        if not parsed:return
        parsed=(request.casefold().removeprefix("the ").rstrip(".!"),*parsed[1:])
        rows=rows[:-2]
    if not parsed:return
    target,action,value=parsed
    if question==_ASK:
        side=_SIDE_CHOICE.fullmatch(answer)
        if not side or target not in _PAIRS:return
        selected=side[1]+" "+target
    else:
        if question==_ASK_PART and target not in _PRONOUNS:return
        selected=re.sub(r"^the ","",answer.rstrip(".!"))
        # Only fixed known nouns are short answers. Never reinterpret free text.
        noun=re.sub(r"^(?:both|left|right) ","",selected)
        if selected not in _ASSEMBLIES and selected!="hair" and noun.removesuffix("s") not in _PAIRS:return
    try:packet=last_packet([rows[-3]])
    except (ValueError,KeyError,TypeError,OverflowError,OSError):return {"invalidPrior":True}
    if packet and packet.get("family")=="authored":
        # Ephemeral routing data only. Never mutate history or an older packet.
        return {**packet,"_pendingEdit":(selected,action,value)}

def _animal_reply(thread,prompt):
    """Only the current thread's immediately preceding question can start a build."""
    if not isinstance(prompt,str) or len(prompt)>100:return
    history=thread.get("messages") if isinstance(thread,dict) else None
    if not isinstance(history,list) or not history:return
    def text(row,role):
        if not isinstance(row,dict) or row.get("role")!=role:return
        value=row.get("text") or row.get("content")
        if isinstance(value,str) and len(value)<=100:return value.strip()
    rows=history[-2:]
    if text(rows[-1],"user")==prompt.strip():rows.pop()
    if not rows or text(rows[-1],"assistant")!="Which animal would you like to model?":return
    from native_animal_v1 import ANIMALS
    answer=" ".join(prompt.casefold().split()).rstrip(".!")
    answer=re.sub(r"^(?:an?|the) |,? please$","",answer)
    if answer in ANIMALS:return "@render "+answer
    # Accept a short description while leaving new questions in chat.
    from native_animal_v1 import NOUN,controls
    from native_animal_edit_v1 import _PALETTE
    if not NOUN.search(answer) or not controls(answer):return
    rest=NOUN.sub("",answer)
    words=set("with and a an long short striped spotted fluffy bushy thin tail upright floppy ears lean standing walking tall legs eyes paws fur coat black white grey".split())
    if all(word in words or word in _PALETTE for word in rest.split()):
        return "@render "+answer

def _prior_for_edit(row,ordinary,animal_edit):
    from native_animal_edit_v1 import is_animal
    try:
        packet=last_packet([row])
        if not packet:return
        if packet.get("family")=="authored" and "modelGzip" in packet:
            # Never infer the subject from the prompt, packet title or preview.
            # This also keeps broad legacy verbs like "make" out of animal chat.
            if is_animal(source_document(packet)):
                return packet if animal_edit else None
        if ordinary:return packet
    except (ValueError,KeyError,TypeError,OverflowError,OSError,EOFError,AssertionError,IndexError,AttributeError,zlib.error):
        return {"invalidPrior":True}

def select_prior(thread,prompt):
    if not isinstance(thread,dict) or not isinstance(prompt,str):return None
    history=thread.get("messages")
    if not isinstance(history,list) or not history:return None
    user_text=prompt
    reply=_scope_reply(history,prompt)
    if reply is not None:return reply
    explicit=render_command(prompt)
    if explicit is not None:
        # A noun-only command creates a new model; clear edit/rerender commands
        # retain the server-owned previous document.
        if not explicit or NEW.search(explicit):return None
        if re.match(r"^\s*(?:render|rerender|re-render)\s+(?:a|an|another)\b",explicit,re.I):return None
        prompt=explicit
    # Creation and ordinary conversation should not be consumed by a previous
    # model just because the user started with "make" or "render".
    if re.match(r"^\s*(?:(?:please|could you|would you|can you|now)\s+){0,4}(?:make|render)\s+(?:me\s+)?an?\s+",prompt,re.I):
        return None
    from native_animal_edit_v1 import ASK_CHANGE,ASK_SIDE,CUSTOM,edit_hint
    ordinary=revision_request(prompt)
    if not ordinary:
        if len(prompt)>2000 or NEW.search(prompt) or UNRELATED.search(prompt):return None
        # "Set a timer" and similar non-model actions must remain in chat.
        ordinary=bool(ACTION.search(prompt) and (
            not re.search(r"\b(?:set|turn|paint|dye)\b",prompt,re.I) or _appearance(prompt)))
    hint=edit_hint(prompt)
    if hint and not ordinary:
        # "A fox with blue eyes" names a subject, even when its description
        # contains valid edits. Require an instruction when naming a species.
        from native_animal_v1 import NOUN
        if NOUN.search(prompt) and not re.search(
                r"\b(?:make|give|change|set|add|paint|dye|recolou?r|colou?r|adjust|scale|too)\b",prompt,re.I):
            return None
    if not ordinary and not hint:return None
    animal_edit=hint or modeling_continuation(prompt) or re.fullmatch(
        r"\s*(?:please\s+)?(?:re-?render|render|improve|refine|revise)"
        r"(?:\s+(?:it|the same model|the model|this model|again|the same render)){1,3}\s*[.!]?\s*",prompt,re.I)
    # Never resolve "it" by walking past unrelated replies, local-only copies
    # or a more recent broken checkpoint. Known questions may be answered by
    # repeating a complete edit, in addition to a short side choice.
    from swrlz_native_job import PACKET_START
    skip_edit=False
    skip_animal=False
    for row in reversed(history[-40:]):
        if not isinstance(row,dict):continue
        value=row.get("text") or row.get("content") or ""
        if not isinstance(value,str):break
        if row.get("role")=="user":
            if value==user_text or modeling_continuation(value):continue
            if skip_animal and edit_hint(render_command(value) or value):
                skip_animal=False
                continue
            if skip_edit and _appearance(render_command(value) or value):
                skip_edit=False
                continue
            break
        if row.get("role")!="assistant":continue
        if PACKET_START in value:
            return _prior_for_edit(row,ordinary,animal_edit)
        if hint and value.strip() in (ASK_SIDE,ASK_CHANGE,CUSTOM,"The requested settings are already in place."):
            skip_animal=True
            continue
        if value.strip() in _CLARIFICATIONS:
            skip_edit=True
            continue
        if ("Private conversation search encountered a temporary storage or indexing error." in value
            or "[Native model and render attached to this earlier message.]" in value
            or "Refinement is incomplete." in value
            or re.search(r"The modeling program could not be completed \([A-Z_]{1,80}\)\. The previous model remains unchanged\.",value)):
            continue
        break
    return None

def _patch_species_reply(source):
    # Upgrade installed stations, too. Only change the worker's prompt. The
    # original message, owner-scoped thread and request identifiers stay intact.
    marker="# SWRLZ_NATIVE_SPECIES_REPLY_V1"
    if marker in source:return source
    anchor="# SWRLZ_NATIVE_REVISION_STATION_V1"
    lines=source.splitlines(keepends=True)
    positions=[i for i,line in enumerate(lines) if line.strip()==anchor]
    if len(positions)!=1:raise ValueError("NATIVE_SPECIES_REPLY_SOURCE_DRIFT")
    i=positions[0]
    indent=lines[i].split(anchor)[0]
    lines[i+1:i+1]=[indent+marker+"\n",
        indent+"if _native_prior is None:\n",
        indent+"    from native_revision_v1 import _animal_reply\n",
        indent+"    _species_request = _animal_reply(t,prompt)\n",
        indent+"    if _species_request: payload['prompt'] = _species_request\n"]
    result="".join(lines);compile(result,"station.py","exec")
    return result

def patch_station(source):
    """Use full owner-scoped thread before its bounded inference projection."""
    import ast
    marker="# SWRLZ_NATIVE_REVISION_STATION_V1"
    if marker in source:return _patch_species_reply(patch_overlap_route(source))
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="send")
    hist=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and ast.unparse(n)=="history = _history_projection(t)"]
    payload=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="payload" and isinstance(n.value,ast.Dict) and {"requestId","threadId","prompt","history"}<=set(k.value for k in n.value.keys if isinstance(k,ast.Constant))]
    if len(hist)!=1 or len(payload)!=1 or hist[0].lineno>=payload[0].lineno:raise ValueError("REVISION_STATION_SOURCE_DRIFT")
    lines=source.splitlines(keepends=True)
    ind=" "*payload[0].col_offset
    lines[payload[0].end_lineno:payload[0].end_lineno]=[ind+marker+"\n",ind+"if _native_prior is not None:\n",ind+"    payload['_native_revision_packet_v1'] = _native_prior\n"]
    ind=" "*hist[0].col_offset
    lines[hist[0].lineno-1:hist[0].lineno-1]=[ind+"from native_revision_v1 import select_prior as _select_native_prior\n",ind+"_native_prior = _select_native_prior(t,prompt)\n"]
    result="".join(lines);compile(result,"station.py","exec")
    return _patch_species_reply(patch_overlap_route(result))

def patch_overlap_route(source):
    import ast
    marker="# SWRLZ_NATIVE_MODEL_OVERLAP_GATE_V1"
    if marker in source:return source
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="send")
    calls=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and ast.unparse(n.func)=="project_work_registry.is_overlap_question"]
    if not calls:return source
    if len(calls)!=2 or any(ast.unparse(c)!="project_work_registry.is_overlap_question(prompt)" for c in calls):raise ValueError("NATIVE_OVERLAP_SOURCE_DRIFT")
    lines=source.splitlines(keepends=True)
    for n in sorted(calls,key=lambda n:(n.lineno,n.col_offset),reverse=True):
        if n.lineno!=n.end_lineno:raise ValueError("NATIVE_OVERLAP_MULTILINE_DRIFT")
        line=lines[n.lineno-1];original="project_work_registry.is_overlap_question(prompt)"
        if line.count(original)!=1:raise ValueError("NATIVE_OVERLAP_CALL_DRIFT")
        lines[n.lineno-1]=line.replace(original,"(_native_prior is None and not _explicit_native_request(prompt) and "+original+")",1)
    s="".join(lines)
    tree=ast.parse(s);fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="send")
    goals=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and ast.unparse(n.func)=="project_work_registry.declared_goal"]
    if len(goals)!=1 or ast.unparse(goals[0])!="project_work_registry.declared_goal(prompt)":raise ValueError("NATIVE_DECLARATION_SOURCE_DRIFT")
    lines=s.splitlines(keepends=True);n=goals[0]
    lines[n.lineno-1]=lines[n.lineno-1].replace("project_work_registry.declared_goal(prompt)","(_native_prior is None and not _explicit_native_request(prompt) and project_work_registry.declared_goal(prompt))",1)
    anchors=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and ast.unparse(n).startswith("_native_prior = _select_native_prior(")]
    if len(anchors)!=1:raise ValueError("NATIVE_PRIOR_ROUTE_DRIFT")
    n=anchors[0];ind=" "*n.col_offset
    lines[n.lineno:n.lineno]=[ind+marker+"\n",ind+"from native_revision_v1 import explicit_native_request as _explicit_native_request\n"]
    result="".join(lines);compile(result,"station.py","exec");return result

def explicit_native_request(prompt):
    from swrlz_native_route import native_intent,RECIPE_ONLY
    return render_command(prompt) is not None or guided_continuation(prompt) or bool(native_intent(prompt) and not RECIPE_ONLY.search(prompt))

def patch_router(source):
    from swrlz_native_route import _insert
    return _insert(source,"dispatch", """if isinstance(payload,dict):
    payload=dict(payload)
    _prior=payload.pop('_native_revision_packet_v1',None)
    if _prior is not None and not any(payload.get(k) for k in ('githubAction','githubStart','githubSourceChangeTask','sourceChangeIdentity','githubChatFileAction','githubDirectTestTxt')):
        yield from _native_revise(payload.get('prompt',''),_prior)
        return""","revise_events as _native_revise","SWRLZ_NATIVE_REVISION_ROUTER_V1",module="swrlz_native_job")

def scoped_selftest():
    from unittest.mock import patch
    from swrlz_native_job import PACKET_START,PACKET_END
    keys="torso-cuirass face neck-liner gorget-rim gorget-fur hip-plates tabard mantle-left mantle-right bracer-left bracer-right hair-clasp hair-crown hair-lock-left"
    doc={"parts":[dict(id=k,color="#303040",material="metal") for k in keys.split()]}
    prior={"family":"authored"}
    def targets(prompt,p=prior):
        program,question=scoped_edit(prompt,doc,p)
        assert not question and program
        return [op["target"] for op in program["ops"]]
    assert targets("Could you make her scarf and cape violet?")==["gorget-rim","mantle-left","mantle-right"]
    assert targets("make both hip plates steel")==["hip-plates"]
    assert targets("make the fur collar ivory")==["gorget-fur"]
    assert targets("make her cape and tabard navy")==["mantle-left","mantle-right","tabard"]
    assert targets("color the hair #c3abcd")==["hair-crown","hair-lock-left"]
    assert targets("change the finish of the right bracer to matte")==["bracer-right"]
    assert scoped_edit("make the bracer gold",doc,prior)==(None,_ASK)
    assert scoped_edit("make it teal",doc,prior)==(None,_ASK_PART)
    assert scoped_edit("make her nose smaller",doc,prior)==(None,None)
    assert scoped_edit("make the scarf red and widen the waist",doc,prior)==(None,None)
    assert scoped_edit("make the scarf red",doc,{"family":"cube"})==(None,None)
    assert scoped_edit("make the scarf #303040",doc,prior)==(None,_SAME_COLOR)
    op={"op":"scoped_edit","targets":["mantle-left","mantle-right"]}
    assert targets("make it red",{**prior,"lineage":{"operation":op}})==op["targets"]
    assert scoped_edit("make it red",doc,{**prior,"lineage":{"operation":{"op":"vision-guided-targeted-revision"}}})==(None,_ASK_PART)
    def assistant(value):return {"role":"assistant","text":value}
    def user(value):return {"role":"user","content":value}
    saved=assistant(PACKET_START+"fixture"+PACKET_END)
    def resolve(rows,request):
        return select_prior({"messages":rows+[user(request)]},request)
    with patch("swrlz_native_job.packet_from_output",side_effect=lambda raw:prior.copy()):
        asked=[saved,user("@render make the bracer violet"),assistant(_ASK)]
        assert targets("both",resolve(asked,"both"))==["bracer-left","bracer-right"]
        assert resolve(asked,"make the left bracer teal")==prior
        asked=[saved,user("make it gold"),assistant(_ASK_PART)]
        assert targets("scarf",resolve(asked,"scarf"))==["gorget-rim"]
        asked+=[user("bracer"),assistant(_ASK)]
        assert targets("left",resolve(asked,"left"))==["bracer-left"]
        assert resolve(asked+[assistant("Other topic")],"both") is None
        assert resolve([saved,assistant("Other topic")],"make it red") is None
        assert resolve([saved,assistant("swrlz-local-model:"+"c"*32)],"make it red") is None
        assert resolve([saved],"keep going")==prior
        assert resolve([saved],"set a timer") is None
        assert resolve([saved],"@render make a new lantern") is None
        assert resolve([saved],"@render make a lantern") is None
        assert resolve([saved],"@render could you make the scarf purple?")==prior
    assert "_pendingEdit" not in prior
    print("SWRLZ_NATIVE_SCOPED_EDIT_FIXTURES_OK")


def selftest():
    scoped_selftest()
    from swrlz_native_geometry import build
    doc,stats,raw=build("sword")
    p={"modelGzip":base64.b64encode(gzip.compress(raw)).decode(),"geometry":stats}
    raw2,s2,l2=prepare(p,"Make the blades 40% wider")
    d2=json.loads(raw2)
    assert l2["revision"]==2 and l2["parentSha256"]==stats["sha256"] and l2["changedPartIds"]
    assert len(d2["parts"])==len(doc["parts"])
    assert all(a==b for a,b in zip(doc["parts"],d2["parts"]) if a["group"]!="Blade")
    p2={"modelGzip":base64.b64encode(gzip.compress(raw2)).decode(),"geometry":s2,"lineage":l2}
    raw3,s3,l3=prepare(p2,"Make the crystal red")
    d3=json.loads(raw3)
    assert l3["revision"]==3 and l3["parentSha256"]==s2["sha256"]
    assert l3["changedPartIds"]==["crystal"] and all(a==b for a,b in zip(d2["parts"],d3["parts"]) if a["id"]!="crystal")
    assert prepare(p2,"Render it again")[0]==raw2
    assert revision_request("Make the blades wider") and revision_request("continue")
    assert modeling_continuation("Keep refining continue where you left off")
    assert not modeling_continuation("Continue checking my imported conversations")
    from swrlz_native_job import PACKET_START,PACKET_END
    row={"role":"assistant","text":PACKET_START+"fixture"+PACKET_END}
    history=[row,{"role":"user","text":"Keep refining continue where you left off"},{"role":"assistant","text":"Private conversation search encountered a temporary storage or indexing error."},{"role":"user","text":"Continue"},{"role":"assistant","text":"[Native model and render attached to this earlier message.]"}]
    original=globals()["last_packet"]
    try:
        globals()["last_packet"]=lambda rows:p if rows==[row] else None
        assert select_prior({"messages":history},"Continue")==p
        assert select_prior({"messages":history},"Keep refining continue where you left off")==p
        assert select_prior({"messages":history+[{"role":"user","text":"What is the weather?"},{"role":"assistant","text":"A weather answer."}]},"Continue") is None
        assert select_prior({"messages":history+[{"role":"user","text":"@render a new model"}]},"Continue") is None
    finally:globals()["last_packet"]=original
    print("SWRLZ_NATIVE_CONTEXT_RESUME_FIXTURES_OK")
    assert modeling_continuation("Continue refining the existing editable sheep model toward realistic animal anatomy.\n"+("Correct geometry and compare. "*100))
    assert not modeling_continuation("Continue refining the existing GitHub project model")
    assert not modeling_continuation("Continue checking whether our projects overlap")
    assert render_command("  @Render: dragon\nstone wings")=="dragon\nstone wings"
    assert render_command("@render") == "" and render_command("@renderer test") is None and render_command("Explain @render") is None
    assert select_prior({"messages":[]},"@render a lantern") is None
    assert not revision_request("Create another sword") and not revision_request("Fix the GitHub code")
    try:prepare(p2,"Improve it")
    except ValueError:pass
    else:raise AssertionError("Unsupported edit must not fabricate a revision")
    station="def send():\n    history = _history_projection(t)\n    payload = {'requestId':rid,'threadId':tid,'prompt':prompt,'history':history}\n    return payload\n"
    patched=patch_station(station)
    assert patch_station(patched)==patched and "_select_native_prior(t,prompt)" in patched
    router="def dispatch(model_id,payload):\n    yield {'type':'DELTA','text':'ordinary'}\n"
    patched=patch_router(router)
    assert patch_router(patched)==patched
    assert "payload.pop('_native_revision_packet_v1',None)" in patched
    fixture="def send(prompt,t):\n    _native_prior = _select_native_prior(t,prompt)\n    if project_work_registry.is_overlap_question(prompt):return 'overlap'\n    if not project_work_registry.is_overlap_question(prompt) and project_work_registry.declared_goal(prompt):return 'declared'\n    return 'native'\n"
    candidate=patch_overlap_route(fixture)
    assert patch_overlap_route(candidate)==candidate
    from types import SimpleNamespace
    ns={"_select_native_prior":lambda t,p:t,"project_work_registry":SimpleNamespace(is_overlap_question=lambda p:True,declared_goal=lambda p:True)}
    exec(candidate,ns)
    assert ns["send"]("Continue refining the existing editable sheep model.",{})=="native"
    assert ns["send"]("Do our project declarations overlap?",None)=="overlap"
    print("SWRLZ_NATIVE_OVERLAP_GATE_FIXTURES_OK")
    print("SWRLZ_NATIVE_REVISION_FIXTURES_OK")

if __name__=="__main__":selftest()
