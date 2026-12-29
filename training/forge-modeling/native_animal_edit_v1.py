"""Bounded edits on an existing native animal. Never regenerate from a prompt."""
import copy
import re

from swrlz_native_geometry import validate

ASK_SIDE = 'Which side should I change? Reply with left, right or both.'
ASK_CHANGE = 'Please give each part and change together, for example “longer tail and blue eyes”.'
CUSTOM = 'That would replace custom paint. Please choose a different part or edit the paint directly.'
_PALETTE = {
    'ginger':'#CE6227','charcoal':'#43454F','chestnut':'#8F4733',
    'white':'#F1ECE4','cream':'#E9D4AB','black':'#212029','gray':'#868891','silver':'#B4BEC8',
    'brown':'#89553C','chocolate':'#58372F','tan':'#BF9264','rust':'#AF4E2C','orange':'#DC7634',
    'red':'#BD493B','gold':'#DCAB4C','yellow':'#EDC641','amber':'#E8A532','hazel':'#987243',
    'green':'#44985C','emerald':'#23996A','blue':'#427DCA','ice blue':'#98DBF6','sky blue':'#71BDE2',
    'teal':'#309991','cyan':'#50D5E0','purple':'#8754BD','violet':'#9564DB','pink':'#DE90AB',
}
_MARKS = {'plain':'solid','solid':'solid','sable':'sable','striped':'striped','stripes':'striped',
          'spots':'spotted','spotted':'spotted','dappled':'dapple','dapple':'dapple','roan':'roan',
          'woolly':'wool','wool':'wool','tuxedo':'tuxedo'}
_GROUP = re.compile(r'Fauna ([a-z]+) (solid|sable|tuxedo|striped|spotted|dapple|roan|wool) ([a-z]+)')
_SIZE = {
    'longer':('length',1),'lengthen':('length',1),'extend':('length',1),'taller':('length',1),
    'shorter':('length',-1),'shorten':('length',-1),
    'bigger':('size',1),'larger':('size',1),'enlarge':('size',1),'grow':('size',1),'increase':('size',1),
    'smaller':('size',-1),'shrink':('size',-1),'reduce':('size',-1),'decrease':('size',-1),
    'fluffier':('width',1),'fluffy':('width',1),'bushier':('width',1),'bushy':('width',1),
    'fuller':('width',1),'thicken':('width',1),'thicker':('width',1),'wider':('width',1),
    'broader':('width',1),'bulkier':('width',1),'widen':('width',1),
    'thinner':('width',-1),'narrower':('width',-1),'slimmer':('width',-1),'slender':('width',-1),
    'leaner':('width',-1),'lean':('width',-1),'slim':('width',-1),'narrow':('width',-1),'sleeker':('width',-1),
}
_TARGET = re.compile(r'\b(?:fore ?paws?|hind ?paws?|front paws?|back paws?|paws?|feet|tail|ears?|eyes?|'
                     r'irises|iris|snout|muzzle|body|waist|torso|build|legs?|coat|markings?|patterns?|fur|mane|ruff|nose)\b')
_ACTION = re.compile(r'(?<!\w)(?:#[a-f0-9]{6}|'+'|'.join((*_PALETTE,*_SIZE,*_MARKS))+r')\b')
_BLOCK = re.compile(r"\b(?:no|not|never|don'?t|do not|without|leave|keep|preserve|retain|unchanged|untouched|except|avoid)\b")
_SPLIT = re.compile(r'\s*(?:,|;|\n|\.(?!\d)|\b(?:and|then|also|but|with|plus)\b|(?=\b(?:keep|leave|without|except|preserve|retain|don.t)\b))\s*')
_AMOUNT = re.compile(r'(\d*\.?\d+)\s*(%|percent\b|x\b|times\b)')
_FILLER = re.compile(r"\b(?:the|a|an|can|we|you|could|would|please|now|instead|only|just|its|his|her|their|my|this|that|"
                     r"both|left|right|all|little|bit|slightly|tad|much|very|even|really|somewhat|slight|again|too|it|them|"
                     r"continue|refine|refining|adjust|give|make|set|change|turn|add|paint|dye|colou?r|recolou?r|tint|"
                     r"to|by|of|on|in|for|size|length|width|thickness|down|up|overall|patterned|scale|one|as)\b")


class Clarify(ValueError):
    pass


def is_animal(doc):
    return isinstance(doc,dict) and isinstance(doc.get('parts'),list) and any(
        p.get('id')=='body' and isinstance(p.get('group'),str) and p['group'].endswith(' body') and _GROUP.fullmatch(p['group'])
        for p in doc['parts'] if isinstance(p,dict))


def _normalize(prompt):
    from native_animal_v1 import NOUN
    s=prompt.casefold().replace('’',"'").replace('grey','gray').replace('golden','gold').replace('×','x')
    s=re.sub(r'\b(?:keep going|keep working|continue working)\b','continue',s)
    # Fit ordinary feedback to the same validated operations, never a free-form program.
    s=re.sub(r"^(?:i want|i would like|i'd like|i think|maybe)\s+","",s)
    s=re.sub(r"\b(?:should be|could be|needs? to be|to be|preferably)\b"," ",s)
    s=re.sub(r"\b(?:she|he|him)\b","it",s)
    s=re.sub(r"\b(make|give|turn) her\b",r"\1 it",s)
    s=" ".join(s.split())
    s=re.sub(r"\b(it|body) (?:still )?(?:looks?|seems?|feels?|is) (?:a (?:bit|little) )?(?:too )?(?:chunky|bulky|thick|wide|heavy)\b(?:,? (?:more )?(?:slender|lean|slimmer|thinner)(?: is (?:the )?idea)?)?",r"\1 leaner",s)
    s=re.sub(r"\bmore (?:slender|lean|slim)\b","leaner",s)
    s=re.sub(r"\bmore (?:fluffy|bushy)\b","bushier",s)
    s=NOUN.sub('it',s.replace("'s ", " "))
    s=re.sub(r'\b(?:animal|model|quadruped)\b','it',s)
    s=re.sub(r'\b(?:hooves|socks)\b','paws',s)
    s=re.sub(r'\b(?:hoof|foot)\b','paw',s)
    s=re.sub(r'\b(?:snowy|snow) white\b','white',s)
    s=re.sub(r'\b(?:is |are |look |looks )?too (short|small|long|big|thin|thick)\b',
             lambda m:dict(short='longer',long='shorter',small='bigger',big='smaller',thin='thicker',thick='thinner')[m[1]],s)
    s=re.sub(r'\b(less|more) (fluffy|bushy|slender|lean)\b',lambda m:(
        'thinner' if (m[1]=='less')!=(m[2] in ('slender','lean')) else 'thicker'),s)
    s=re.sub(r'\b(?:left|right|both|ice|sky|front|back|hind|fore)-',lambda m:m[0][:-1]+' ',s)
    s=re.sub(r'\b(?:left and right|right and left)\b','both',s)
    s=re.sub(r'\b(?:double|twice)\b','2x',s)
    s=re.sub(r'\bhalf\b','0.5x',s)
    s=re.sub(r'\b(?:as )?(long|wide|thick|big|large|tall)\b(?=\s*(?:$|and\b|,|as\b))',
             lambda m:dict(long='longer',wide='wider',thick='thicker',big='bigger',large='larger',tall='taller')[m[1]],s)
    s=re.sub(r'\b(?:a )?factor of (\d*\.?\d+)\b',r'\1x',s)
    s=re.sub(r'\b(?:remove|clear) (?:the |its )?(?:stripes|markings|spots)\b','solid coat',s)
    return re.sub(r'[ \t]+',' ',s).strip(' !?:').rstrip('.')


def _target(s):
    names=_TARGET.findall(s)
    sides=re.findall(r'\b(?:left|right|both)\b',s)
    side=sides[0] if sides else ''
    if len(sides)>1:raise Clarify(ASK_SIDE)
    if not names:return None
    aliases={'irises':'eye','iris':'eye','snout':'muzzle','feet':'paw','torso':'body','waist':'body','build':'body',
             'marking':'pattern','markings':'pattern','patterns':'pattern','fur':'coat',
             'front paw':'forepaw','fore paw':'forepaw','back paw':'hindpaw','hind paw':'hindpaw'}
    targets={aliases.get(n,aliases.get(n.removesuffix('s'),n.removesuffix('s'))) for n in names}
    if targets=={'coat','pattern'}:targets={'coat'}
    if len(targets)!=1:raise Clarify(ASK_CHANGE)
    return targets.pop(),side,names[0]


def _actions(s):
    values=_ACTION.findall(s)
    amounts=_AMOUNT.findall(s)
    if len(amounts)>1:raise Clarify('Use one amount per change.')
    if amounts and not values:
        axis='length' if 'length' in s else 'width' if 'width' in s or 'thickness' in s else 'size'
        if amounts[0][1] in ('%','percent') and not re.search(r'\b(?:to|scale)\b',s):
            raise Clarify('Please say whether to increase or decrease the size.')
        values=[dict(length='longer',width='wider',size='larger')[axis]]
    if amounts and (len(values)!=1 or values[0] not in _SIZE):
        raise Clarify('Please pair the amount with a single size change.')
    actions=[]
    for v in values:
        if v in _SIZE:
            axis,sign=_SIZE[v]
            if axis=='size':
                if 'length' in s:axis='length'
                if 'width' in s or 'thickness' in s:axis='width'
            degree=8 if re.search(r'\b(?:little|slightly|bit|slight)\b',s) else 25 if 'much' in s else 16
            factor=1+sign*degree/100
            if amounts:
                number,unit=amounts[0]
                raw=float(number)
                if unit in ('x','times'):factor=raw
                elif re.search(r'\bto\s+\d|\bscale\b',s):factor=raw/100
                else:factor=1+sign*raw/100
                if not .5<=factor<=2:raise Clarify('Choose a scale between 0.5× and 2×.')
                if sign<0 and factor>1:raise Clarify('Please use a factor below 1 for a reduction.')
            actions.append((axis,factor,v))
        elif v in _MARKS:actions.append(('pattern',_MARKS[v],v))
        else:actions.append(('color',_PALETTE.get(v,v.upper()),v))
    return actions


def _requests(s):
    """Resolve adjacent lists such as 'longer and thicker tail' or 'tail and ears larger'."""
    pending_targets=[]
    pending_actions=[]
    requests=[]
    protected=[]
    previous=None
    blocking=False
    for clause in _SPLIT.split(s):
        if not clause:continue
        if _BLOCK.search(clause):
            blocking=True
            protected.append(clause)
            previous=None
            continue
        if blocking and not re.search(r'\b(?:make|give|change|recolou?r|paint|set|turn|adjust|instead)\b',clause):
            if _ACTION.search(clause) or _AMOUNT.search(clause):raise Clarify(ASK_CHANGE)
            protected.append(clause)
            continue
        blocking=False
        residue=_FILLER.sub('',_AMOUNT.sub('',_ACTION.sub('',_TARGET.sub('',clause))))
        if residue.strip():raise Clarify(ASK_CHANGE)
        target=_target(clause)
        actions=_actions(clause)
        side=re.search(r'\b(left|right|both)\b',clause)
        if target is None and side and previous:
            target=(previous[0],side[1],previous[2])
        if not target and actions:
            if any(a[0]=='pattern' for a in actions) or re.search(r'\bit\b',clause) and actions[0][0]=='color':
                target=('coat','','coat')
            elif any(a[2] in ('leaner','lean','slim','slimmer','sleeker','slender') for a in actions) or re.search(r'\bit\b',clause) and actions[0][0]=='width':
                target=('body','','body')
            elif re.search(r'\bit\b',clause) and actions[0][2] in ('taller','shorter'):
                target=('leg','','legs')
        if target:pending_targets.append(target)
        elif actions and previous and not pending_targets:
            pending_targets.append(previous)
        pending_actions.extend(actions)
        if pending_targets and pending_actions:
            requests.extend((t,a) for t in pending_targets for a in pending_actions)
            previous=pending_targets[-1] if len(pending_targets)==1 else None
            pending_targets=[]
            pending_actions=[]
    if pending_targets or pending_actions or not requests:raise Clarify(ASK_CHANGE)
    return requests,protected


def _candidate(prompt):
    if not isinstance(prompt,str) or len(prompt)>1000:return ''
    from native_animal_v1 import NOUN
    if NOUN.search(prompt) and not re.search(
            r"\b(?:make|give|change|set|add|paint|dye|recolou?r|colou?r|adjust|scale|too|extend|lengthen|shorten|shrink|enlarge|increase|decrease)\b",prompt,re.I):
        return ''
    s=_normalize(prompt)
    if prompt.rstrip().endswith('?') and not re.search(r'\b(?:can|could|would) (?:we|you)\b',s):return ''
    if re.search(r'\b(?:why|when|how|which|where|what|new|another|create|generate|build a|explain|draw|code|write|tell|show|describe)\b',s):return ''
    if re.search(r'\b(?:make|render|into) (?:me )?an? (?:[a-z]+ )*it\b',s):return ''
    if not (_ACTION.search(s) or _AMOUNT.search(s)):return ''
    if re.search(r"\b(?:make it|give it|add) (?:a |an )?(?:new|different|another|it)\b",s):return ''
    if not (_TARGET.search(s) or re.search(r'\b(?:leaner|slimmer|make it|give it|add stripes|add spots)\b',s)):return ''
    return s


def side_reply(request,answer):
    """Resolve just one missing side, reusing the bounded edit grammar."""
    match=re.fullmatch(r"(?:the )?(left|right|both)(?: one| sides?)?(?:,? please)?[.!]*",answer)
    if not match or not edit_hint(request):return
    source=_normalize(request)
    targets=list(_TARGET.finditer(source))
    if len(targets)!=1 or re.search(r"\b(left|right|both)\b",source):return
    t=targets[0]
    if t[0] not in ("ear","eye","iris","paw","front paw","back paw","forepaw","hindpaw"):return
    full=source[:t.start()]+match[1]+" "+source[t.start():]
    if edit_hint(full):return full


def edit_hint(prompt):
    """For chat routing after checking the previous model."""
    s=_candidate(prompt)
    if not s:return False
    try:_requests(s)
    except Clarify:return False
    return True


_SIDES=('left','right')
_LEGS=tuple(stem+'-'+side for stem in ('foreleg','hindleg') for side in _SIDES)
_ATTACHED=re.compile(r'(?:body|face|ruff|mane|tail|nose|mouth|chin|(?:ear|ear-inner|eye|iris|pupil|glint|whiskers|antler)-(?:left|right))')


def _ids(target,by,geometry=False,protect=False):
    kind,side,name=target
    paired=kind in ('ear','eye','paw','forepaw','hindpaw','leg')
    if not paired and side:raise Clarify('Use a side only for a paired part.')
    sides=(side,) if side in _SIDES else _SIDES
    if paired and not side and name not in ('feet','irises') and (name=='iris' or not name.endswith('s')) and not protect:
        raise Clarify(ASK_SIDE)
    if kind in ('coat','pattern'):
        return [k for k,p in by.items() if _GROUP.fullmatch(p.get('group',''))]
    if kind=='muzzle':
        if not (geometry or protect):raise Clarify('For a muzzle, specify longer or shorter.')
        return [k for k in by if k in ('face','nose','mouth','chin') or k.startswith('whiskers-')]
    if kind=='leg' and geometry:
        if side in _SIDES:raise Clarify('Choose all four legs to keep the paws on the ground.')
        return list(_LEGS)+[k for k in by if _ATTACHED.fullmatch(k)]
    if not paired:return [kind]
    stems={'eye':['iris'],'paw':['forepaw','hindpaw'],'leg':['foreleg','hindleg']}.get(kind,[kind])
    if kind=='ear' and (geometry or protect):stems=['ear','ear-inner']
    if kind=='eye' and protect:stems=['eye','iris','pupil','glint']
    return [stem+'-'+s for stem in stems for s in sides]


def _locks(clauses,by):
    locked=set()
    for clause in clauses:
        if re.search(r'\b(?:rest|everything else|anything else|all else)\b',clause):
            if not _TARGET.search(clause):continue
        names=_TARGET.findall(clause)
        side=re.search(r'\b(left|right)\b',clause)
        for name in names:
            target=_target((side[1]+' ' if side else '')+name)
            if target[0] in ('coat','pattern'):
                locked.add(target[0])
            else:locked.update(_ids(target,by,protect=True))
        if re.search(r'\b(?:head|face|muzzle)\b',clause):
            locked.update(k for k in by if k.startswith(('ear-','eye-','iris-','face','nose','mouth')))
        if not names and re.search(r'\b(?:colou?rs?|palette|paint|material|texture)\b',clause):
            locked.add('color')
        if re.search(r'\b(?:shape|geometry|proportions)\b',clause):locked.add('shape')
        if not names and not re.search(r'\b(?:head|face|muzzle|colou?rs?|palette|paint|materials?|textures?|shape|geometry|proportions|pose|stance|topology|transforms?)\b',clause):
            raise Clarify('Please name the parts to leave unchanged.')
    return locked


def _plan(requests,by,locked):
    """Compile all requests before touching a mesh. Specific tints override the coat dye."""
    appearance={}
    shape={}
    coat={}
    summary=[]
    for target,(axis,value,word) in requests:
        kind,side,name=target
        geometry=axis in ('width','length','size')
        keys=_ids(target,by,geometry)
        if not keys or any(k not in by for k in keys):
            raise Clarify('That part is missing from this animal.')
        broad=kind in ('coat','pattern')
        if axis=='pattern' and not broad or axis=='color' and kind=='pattern':
            raise Clarify('Specify a coat pattern, such as stripes or spots.')
        if geometry and not (kind in ('ear','tail') or kind=='body' and axis=='width' or kind in ('leg','muzzle') and axis=='length'):
            raise Clarify('I can resize the ears or tail, adjust body width, change leg height or shorten or lengthen the muzzle.')
        affects_coat=not geometry and any(_GROUP.fullmatch(by[k]['group']) for k in keys)
        if (axis in locked or geometry and 'shape' in locked or affects_coat and 'coat' in locked
                or set(keys)&locked and not (broad and axis=='color')):
            raise Clarify('That change affects a protected area. Please resolve the conflicting instructions.')
        if geometry:
            # Both surfaces of an ear use the same deformation. Leg height is one coordinated edit.
            roots=['legs'] if kind=='leg' else ['muzzle'] if kind=='muzzle' else [k for k in keys if not k.startswith('ear-inner-')]
            for root in roots:
                controls=shape.setdefault(root,{})
                if axis in controls or 'size' in controls or axis=='size' and controls:raise Clarify(ASK_CHANGE)
                controls[axis]=value
            label=axis+' '+format(value,'.4g')+'×'
        else:
            for k in keys:
                if k in locked:continue
                store=coat if broad and axis=='color' else appearance
                if (k,axis) in store and store[k,axis]!=value:raise Clarify(ASK_CHANGE)
                store[k,axis]=value
                # Individual sock colors supersede the natural marking.
                if kind in ('paw','forepaw','hindpaw') and by[k]['group'].endswith(' paw'):
                    appearance[k,'role']='sock'
            label=word
        summary.append(' '.join(filter(None,(side,name,label))))
    return shape,{**coat,**appearance},', '.join(summary)


def _paint(by,groups,appearance):
    from native_authoring_v1 import procedural_paint
    from native_coat_v1 import paint
    touched=set()
    for (key,axis),value in appearance.items():
        p=by[key]
        if axis=='color' and p['color'].casefold()==value.casefold():continue
        if axis=='pattern' and _GROUP.fullmatch(p['group'])[2]==value:continue
        if key not in touched and p.get('uvPaintPNG'):
            owned=paint(p) or procedural_paint(p)
            if p['uvPaintPNG']!=owned.get('uvPaintPNG') or p.get('uvPaintOffset',[0,0])!=[0,0]:
                raise Clarify(CUSTOM)
        touched.add(key)
        if axis=='color':
            p['color']=value
        else:
            species,pattern,role=_GROUP.fullmatch(p['group']).groups()
            if axis=='role':role=value
            else:pattern=value
            p['group']=f'Fauna {species} {pattern} {role}'
    # A dye on a single foot can split an existing paint group.
    if any(axis in ('pattern','role') for key,axis in appearance):
        members={}
        for key,p in by.items():members.setdefault(p['group'],[]).append(key)
        ids={g['name']:g['id'] for g in groups}
        groups[:]=[{'id':ids.get(k,'group-'+k.lower()),'name':k,'members':v} for k,v in members.items()]
    # A pattern change also affects parts whose base dye has not changed.
    for key,axis in appearance:
        if axis in ('pattern','role') and key in touched:
            p=by[key]
            new=paint(p)
            if not new:raise Clarify('This animal has an unsupported coat map.')
            p.update(new)


def _rings(p):
    """Mean of each UV row, omitting the duplicate seam column."""
    mesh=p['topologyMesh']
    pos=mesh['positions']
    uv=mesh['uvs']
    rows={}
    for i,(u,v) in enumerate(zip(uv[::2],uv[1::2])):
        if u==1:continue
        row=rows.setdefault(v,[0.,0.,0.,0])
        for j in range(3):row[j]+=pos[3*i+j]
        row[3]+=1
    if not rows or min(rows)!=0 or max(rows)!=1:raise Clarify('This mesh no longer has its original UV rows.')
    return {v:tuple(c/n for c in (x,y,z)) for v,(x,y,z,n) in rows.items()}


def _resize(parts,controls,tail):
    centers=_rings(parts[0])
    root=centers[0]
    length=controls.get('length',controls.get('size',1))
    width=controls.get('width',controls.get('size',1))
    # The inset spans 15% to 84% of the pinna. Sample the same outer
    # deformation field at its actual stations, including on floppy ears.
    rows=sorted(centers)
    for p in parts:
        mesh=p['topologyMesh']
        xyz=mesh['positions']
        for i,v in enumerate(mesh['uvs'][1::2]):
            if p is not parts[0]:
                v=.15+.69*v
                j=int(v*(len(rows)-1))
                a,b=rows[j:j+2]
                t=(v-a)/(b-a)
                center=tuple(x+t*(y-x) for x,y in zip(centers[a],centers[b]))
            else:center=centers[v]
            spread=(width-1)*min(1,v*5)
            for j in range(3):
                k=3*i+j
                delta=(xyz[k]-center[j])*spread
                if not tail or j==2 or centers[1][1]>root[1]:delta+=(center[j]-root[j])*(length-1)
                if delta:xyz[k]=round(xyz[k]+delta,6)


def _leg_height(by,factor):
    heights=[]
    for key in _LEGS:
        rows=_rings(by[key])
        heights.append(rows[1][1]-rows[0][1])
    shift=(factor-1)*sum(heights)/len(heights)
    for key,p in by.items():
        if key not in _LEGS and not _ATTACHED.fullmatch(key):continue
        mesh=p['topologyMesh']
        pos=mesh['positions']
        for i,v in enumerate(mesh['uvs'][1::2]):
            pos[3*i+1]=round(pos[3*i+1]+shift*(v if key in _LEGS else 1),6)


def _muzzle(by,factor):
    # The final four of eleven face intervals form the snout. Keep the
    # skull, eye circles and base fixed, and move nose accessories together.
    mesh=by['face']['topologyMesh']
    rows=_rings(by['face'])
    anchor=round(7/11,5)
    if len(rows)!=56 or anchor not in rows:raise Clarify('This face has a different muzzle layout.')
    start=rows[anchor][2]
    span=rows[1][2]-start
    if span<=0:raise Clarify('This face has a different muzzle layout.')
    pos=mesh['positions']
    for i,v in enumerate(mesh['uvs'][1::2]):
        if v>anchor:pos[3*i+2]=round(start+(pos[3*i+2]-start)*factor,6)
    for k,p in by.items():
        if k in ('nose','chin','mouth') or k.startswith('whiskers-'):
            pts=p['topologyMesh']['positions']
            pts[2::3]=[round(z+(factor-1)*span,6) for z in pts[2::3]]


def _shape(by,plan):
    for key,controls in plan.items():
        if key=='legs':_leg_height(by,controls['length'])
        elif key=='muzzle':_muzzle(by,controls['length'])
        elif key=='body':
            # Lift the flank under the floating ribs as the waist narrows.
            # Preserve the dorsal line and taper the change at the shoulders.
            mesh=by[key]['topologyMesh']
            pos=mesh['positions']
            amount=controls['width']-1
            crest=max(pos[1::3])
            for i,v in enumerate(mesh['uvs'][1::2]):
                waist=max(0,1-((v-.44)/.38)**2)**2
                pos[3*i]=round(pos[3*i]*(1+amount*(.56+.44*waist)),6)
                j=3*i+1
                pos[j]=round(pos[j]+.45*amount*waist*(pos[j]-crest),6)
        elif key=='tail':_resize([by[key]],controls,True)
        else:_resize([by[key],by[key.replace('ear-','ear-inner-')]],controls,False)


def edit(prompt,old_doc):
    """Return a copy and summary, or None and a clarification (empty for general inference)."""
    if not is_animal(old_doc):return None,''
    s=_candidate(prompt)
    if not s:return None,''
    try:
        from native_animal_v1 import ANIMALS,NOUN
        species=next(p['group'].split()[1] for p in old_doc['parts'] if p['id']=='body')
        if any(ANIMALS[m[0].casefold()]!=species for m in NOUN.finditer(prompt)):
            return None,'Please refer to the current animal or start a separate model.'
        requests,protected=_requests(s)
        new=copy.deepcopy(old_doc)
        by={p['id']:p for p in new['parts']}
        shape,appearance,summary=_plan(requests,by,_locks(protected,by))
        if appearance:_paint(by,new['meshGroups'],appearance)
        _shape(by,shape)
        if new==old_doc:return None,'The requested settings are already in place.'
        validate(new)
        return new,summary
    except Clarify as exc:
        return None,str(exc)
    except (AssertionError,KeyError,TypeError,IndexError,ValueError,OverflowError,AttributeError):
        return None,'This edit could not preserve the current mesh and ground contact. Try a smaller change.'
