#!/usr/bin/env python3
"""Apply the first OVH chat-context migration to the existing private preview."""
import ast
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.request
import json

SOURCE = Path("/srv/swrlz/source")
PREVIEW = Path("/srv/swrlz/staging/chat-ovh-preview")
TARGET = PREVIEW / "lfm2_700m_engine.py"
PYTHON = "/srv/swrlz/chat-venv/bin/python"
UNIT = "swrlz-chat-preview.service"

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("Unexpected source shape: " + old[:100])
    return s.replace(old, new, 1)

def patch(s):
    if "OVH_ADAPTIVE_CONTEXT_V1" not in s:
        raise RuntimeError("Expected deployed V1 context patch")
    if "OVH_ADAPTIVE_CONTEXT_V2" in s:
        return s
    start=s.index("    # OVH_ADAPTIVE_CONTEXT_V1")
    end=s.index("    started=time.perf_counter()",start)
    s=s[:start]+r'''
    # OVH_ADAPTIVE_CONTEXT_V1
    # OVH_ADAPTIVE_CONTEXT_V2: port guarded 9B social prefill policy.
    compact_allowed = (
        not file_dialogue and not concise_identity_turn and not identity_followup
        and not reference_structure and not music_policy
        and not any(programming.get(k) for k in (
            "codingTask","failureEvidence","canonicalCarry","artifactMutationRequested",
            "artifactContinuation","newProject","intentContract","needsFailureEvidence"))
        and not any(payload.get(k) for k in (
            "nativeEditorEvidence","onlineContext","githubSourceChangeTask",
            "projectThreadEvidence","archiveEvidence","widgetPresentation",
            "forgeContext","githubAction","githubStart","sourceChangeIdentity","pinnedContext"))
    )
    clean = " ".join(prompt.split())
    compact_math = compact_allowed and not history and bool(re.fullmatch(
        r"(?:(?:hey|hi)\s+§?wyrlz\s*[,!:]?\s*)?"
        r"(?:(?:what is|what's|calculate|compute|solve)\s+)?"
        r"[+-]?\d+(?:\.\d+)?"
        r"(?:\s*[-+*/×÷]\s*[+-]?\d+(?:\.\d+)?)+\s*[?=.]?",
        clean, re.I))
    compact_social = compact_allowed and len(clean)<=170 and bool(re.fullmatch(
        r"(?:"
        r"(?:hi|hello|hey|yo|howdy)(?:[,! ]+§?wyrlz)?(?:[,! ]+(?:how (?:are|r) you|how'?s it going|what'?s up))?"
        r"|how (?:are|r) you|how'?s it going|how have you been|what'?s up"
        r"|(?:pretty|really) (?:good|great|fine|okay)(?: actually| thanks| today)?"
        r"|(?:doing|i'?m doing) (?:good|great|fine|okay|alright)(?: thanks)?"
        r"|that took (?:a while|forever|so long)(?: for you to respond)?(?: lol| lmao)?"
        r"|(?:lol|lmao|lmfao|haha|hahaha|yep|yeah|exactly|nice|cool|awesome)"
        r")[!?. ,]*",clean,re.I))
    # Narrow standalone educational questions, no history or evidence discarded.
    compact_explain = compact_allowed and not history and len(clean)<=160 and bool(re.fullmatch(
        r"(?:what (?:is|are)|define|explain)\s+(?:the\s+)?(?:[A-Za-z][A-Za-z0-9 -]{0,65})"
        r"(?: in (?:one|two|three) sentences)?[?.]?",clean,re.I
    )) and not re.search(r"\b(?:today|current|latest|now|my|our|your|price|weather|news|version|time|date|code|function|script|file|project|repair|fix|write|generate|how|should|best)\b",clean,re.I)
    compact_kind = ("math" if compact_math else "social" if compact_social
                    else "explain" if compact_explain else "standard")
    if compact_kind != "standard":
        system = (
            "You are §wyrlz (Swurlz), an AI assistant distinct from the user. "
            "Answer the actual message directly, naturally and accurately. "
            "Use supplied history for continuity; never invent shared memories, "
            "facts, tool results or actions. Match humor when appropriate. "
            "Be concise for simple questions; honor explicit answer constraints. "
            "Acknowledge uncertainty when necessary."
        )
        if custom_assistant_profile:
            system += "\nUSER ASSISTANT PREFERENCES:\n" + custom_assistant_profile
        if user_profile:
            system += "\nCURRENT USER PROFILE (not assistant identity):\n" + user_profile
        if compact_social:
            system += "\nRespond conversationally using actual supplied context."
        elif compact_math:
            system += "\nCalculate accurately."
    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}

''' + s[end:]
    s=replace_once(s,'        if compact_math:\n            response_tokens=min(128,available_output_tokens)\n            temperature=0.2\n',
        '        if compact_math or compact_social or compact_explain:\n'
        '            response_tokens=min(128 if compact_math else 256,available_output_tokens)\n'
        '            temperature=0.2 if compact_math else 0.4\n')
    s=replace_once(s,'    print(f"CONTEXT_RECEIPT compact_math={compact_math} input_tokens={input_tokens}", flush=True)',
        '    print(f"CONTEXT_RECEIPT profile={compact_kind} input_tokens={input_tokens}", flush=True)')
    return s


def patch_v3(s):
    if "OVH_ADAPTIVE_CONTEXT_V3" in s:
        return s
    if "OVH_ADAPTIVE_CONTEXT_V2" not in s:
        s=patch(s)
    helper=r'''
class _OVHRequestTokenModel:
    """Exact token reuse for one generation only; no shared private text."""
    def __init__(self,model):
        self.model=model
        self.cache={}
        self.hits=0
        self.misses=0
    def tokenize(self,text,add_bos=False):
        key=(bytes(text),bool(add_bos))
        if key in self.cache:
            self.hits+=1
            return list(self.cache[key])
        self.misses+=1
        tokens=self.model.tokenize(text,add_bos=add_bos)
        if len(self.cache)<64 and len(key[0])<=65536:
            self.cache[key]=tuple(tokens)
        return tokens
    def create_chat_completion(self,**kwargs):
        return self.model.create_chat_completion(**kwargs)


def _ovh_small_code(prompt,programming,payload,history):
    if not programming.get("codingTask") or history:
        return False
    if any(programming.get(k) for k in (
        "failureEvidence","canonicalCarry","repairDirection","artifactContinuation",
        "artifactMutationRequested","artifactTargetId","needsFailureEvidence",
        "newProject","failureHistory","behaviorRepairBaseSource","pinnedCodeArtifactCount")):
        return False
    ledger=programming.get("behaviorLedger") or {}
    constraints=programming.get("repairConstraints") or {}
    if any(ledger.get(k) for k in ("suiteKey","currentFailingCases","knownPassingCases",
        "preservePassingCases","regressedCases","resolvedCases","currentTestedArtifact",
        "bestKnownArtifact","currentScore","bestKnownScore")):
        return False
    if any(constraints.get(k) for k in ("unavailableDependencies","forbiddenDependencies",
        "currentReceiptDependencies","carriedUnavailableDependencies","addedDependencies")):
        return False
    if any(payload.get(k) for k in (
        "nativeEditorEvidence","onlineContext","projectThreadEvidence","archiveEvidence",
        "githubContext","githubAction","githubSourceChangeTask","forgeContext","forgeLeaseId",
        "visionJobId","visionReceipt","fileDialogue","pinnedContext","uploadedFiles",
        "attachments","sourceChangeIdentity","privateHistoryIntent","projectVersionRecall")):
        return False
    clean=" ".join(prompt.split())
    if not clean or len(clean)>230 or re.search(r"https?://|www\.|§[eEcC]\b|[{}\x60]|/api/",clean,re.I):
        return False
    if not re.search(r"\b(?:write|create|implement|generate|show|make)\b",clean,re.I):
        return False
    if not re.search(r"\b(?:function|method|short|simple|small|snippet|hello world|example)\b",clean,re.I):
        return False
    if re.search(r"\b(?:fix|debug|repair|refactor|rewrite|edit|modify|update|change|extend|import|repository|repo|github|commit|deploy|existing|project|integration|integrate|engine|server|database|frontend|backend|file|directory|folder|component|error|stack trace|test failure|architecture|library|framework|endpoint|application|webpage|website|web page)\b",clean,re.I):
        return False
    contract=programming.get("intentContract") or {}
    if len(json.dumps(contract,ensure_ascii=False))>4500:
        return False
    if (contract.get("artifactType") in ("web-page","application","repository")
        or (contract.get("languageContract") or {}).get("artifactType") in ("web-page","application","repository")):
        return False
    return True

'''
    s=replace_once(s,"def generate_events(payload):",helper+"def generate_events(payload):")
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V3: guarded standalone code, preserve full repair contracts.
    if _ovh_small_code(prompt,programming,payload,history):
        compact_kind="code"
        contract=dict(programming.get("intentContract") or {})
        if contract.get("originalRequest")==prompt:
            contract.pop("originalRequest")
        system=("You are §wyrlz. Implement the exact requested language, signature, "
                "behavior, examples and negative constraints. Return complete usable code. "
                "Do not claim execution without a real execution receipt. Check the original "
                "requirements against the returned code. Respect requested output format."
                "\n"+CODE_TRUTH_POLICY+"\n"+_response_mode(prompt,programming,history))
        if contract:
            system+="\nSTRUCTURED ACCEPTANCE CONTRACT:\n"+json.dumps(contract,ensure_ascii=False,separators=(",",":"))
        if custom_assistant_profile:
            system+="\nASSISTANT PREFERENCES:\n"+custom_assistant_profile
        if user_profile:
            system+="\nUSER PROFILE (human only):\n"+user_profile
''' + anchor)
    s=replace_once(s,"    model=load()","    model=_OVHRequestTokenModel(load())")
    s=replace_once(s,'    print(f"CONTEXT_RECEIPT profile={compact_kind} input_tokens={input_tokens}", flush=True)',
        '    print(f"CONTEXT_RECEIPT profile={compact_kind} input_tokens={input_tokens}", flush=True)\n'
        '    yield {"type":"STATUS","phase":"OVH_TOKENIZER_CACHE","reason":f"{model.hits}:{model.misses}"}')
    s=replace_once(s,"        elif file_dialogue:\n            response_tokens=min(320,available_output_tokens);temperature=0.35",
        "        elif compact_kind=='code':\n            response_tokens=min(1024,available_output_tokens);temperature=0.30\n"
        "        elif file_dialogue:\n            response_tokens=min(320,available_output_tokens);temperature=0.35")
    # Python 3.11 rejects global (?m) flags embedded in regex alternations.
    rows=s.splitlines(keepends=True)
    matches=[i for i,line in enumerate(rows) if "code_like=bool(re.search(" in line]
    if len(matches)!=1: raise RuntimeError("Unexpected coding validator source shape")
    i=matches[0]
    line=rows[i]
    if "(?m)" in line:
        line=line.replace("(?m)","").replace(r"\\s",r"\s").replace(r"\\b",r"\b")
        line=line.replace(",source,re.I))",",source,re.I|re.M))")
        rows[i]=line
    s="".join(rows)
    ast.parse(s)
    return s



def patch_v4(s):
    s=patch_v3(s)
    if "OVH_ADAPTIVE_CONTEXT_V4" in s: return s
    helper=r'''
def _ovh_conversation_profile(prompt,cognition,programming,payload,history):
    """Select ordinary conversation by existing turn semantics."""
    if programming.get("codingTask") or cognition.get("programming"):
        return False
    if cognition.get("operation") not in ("respond","answer","explain","confirm","decline","correct","continue"):
        return False
    if cognition.get("relation") in ("return-to-prior","expansion","selection","creative-delegation"):
        return False
    if cognition.get("detailMode")=="expanded" or cognition.get("requestedCount") or cognition.get("preserveConstraint"):
        return False
    if cognition.get("sourcePreference")!="unspecified" or cognition.get("deliverable")!="none":
        return False
    if any(payload.get(k) for k in ("privateHistoryIntent","projectVersionRecall","verifiedPrivateAnswer",
        "nativeEditorEvidence","onlineContext","githubSourceChangeTask","projectThreadEvidence",
        "archiveEvidence","widgetPresentation","forgeContext","githubAction","githubStart",
        "sourceChangeIdentity","pinnedContext","uploadedFiles","attachments","visionReceipt")):
        return False
    clean=" ".join(prompt.split())
    if not clean or len(clean)>600 or re.search(r"https?://|www\.|\x60{3}|[{}]",clean,re.I):
        return False
    if re.search(r"\b(?:remember|recall|previous conversations?|saved memory|what did i say|my name|your name|who am i|who are you|how do you work|your capabilities|your limitations|latest|current price|today's news|search|look up|calculate|diagnose|dosage|legal advice|investment advice|write|create|generate|build|deploy|repair|debug|execute|install)\b",clean,re.I):
        return False
    if cognition.get("operation")=="continue" and re.search(r"^(?:continue|keep going|go on|more|again|next|another|do it|go ahead|carry on|finish it|run it|send it)\b",clean,re.I):
        return False
    if history and cognition.get("relation") in ("confirmation","correction","decline","continuation"):
        if any(re.search(r"\x60{3}|\b(?:deploy|commit|execute|repair|source code)\b",str(m.get("content") or m.get("text") or ""),re.I) for m in history[-2:]):
            return False
    return True

def _ovh_compact_core():
    wanted=("DYNAMIC MIRROR","SIMPLE-FIRST","CORRECTION ECONOMY","NO ECHO TAX",
            "OWNERSHIP BEFORE INFERENCE","HUMOR CAUSALITY","EVIDENCE BEFORE AGREEMENT")
    return "\n".join(line for line in BUILTIN_ASSISTANT_PROFILE.splitlines()
                     if any(line.startswith(k+":") for k in wanted))

'''
    s=replace_once(s,"def generate_events(payload):",helper+"def generate_events(payload):")
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V4: broad, guarded natural conversational turns.
    if compact_kind=="standard" and compact_allowed and _ovh_conversation_profile(
            prompt,response_cognition,programming,payload,history):
        compact_kind="conversation"
        system=("You are §wyrlz (Swurlz), an AI assistant distinct from the user. "
                "Respond naturally and directly to the current turn. Maintain real conversation "
                "continuity, preserve the user's preferences and correct attribution. "
                "Do not fabricate memories, experiences, identity, tool results or actions. "
                "Use concise answers when sufficient; expand when the question needs it. "
                "Do not claim a persistent change or action without a verified receipt.\n"
                +" Follow the active thread, interpret humor and metaphor literally only when intended, "
                "prefer the smallest sufficient answer, apply corrections as deltas, avoid repetition, "
                "preserve speaker ownership, and distinguish evidence from agreement. "
                "In the user's messages I/me means the user and you means the assistant. "
                "Respect explicit scope and output constraints. "
                +"Current turn relation: "+str(response_cognition.get("relation"))+
                "; operation: "+str(response_cognition.get("operation"))+".")
        if custom_assistant_profile:
            system+="\nUSER ASSISTANT PREFERENCES:\n"+custom_assistant_profile
        if user_profile:
            system+="\nCURRENT USER PROFILE:\n"+user_profile
        if temporal and re.search(r"\b(?:earlier|today|yesterday|last night|tomorrow|ago|since|this morning)\b",prompt,re.I):
            system+="\nServer-derived time context (not physical location): "+json.dumps(temporal,ensure_ascii=False,separators=(",",":"))
        if social_style:
            system+="\n"+social_style
        if version_lesson:
            system+="\n"+version_lesson
        if lesson:
            system+="\n"+lesson
''' + anchor)
    s=replace_once(s,'    yield {"type":"STATUS","phase":"LOADING"}',
        '    yield {"type":"STATUS","phase":"OVH_CONTEXT_PREP","reason":"Preparing the relevant conversation context."}\n'
        '    yield {"type":"STATUS","phase":"LOADING","reason":"Connecting to the resident model."}')
    anchor='        yield {"type":"RESOURCE","cpuCapacity":_cpu_capacity(),"decodeThreads":_thread_plan()[0],"batchThreads":_thread_plan()[1],"maxResponseTokens":response_tokens}'
    s=replace_once(s,anchor,anchor+'\n'
        '        yield {"type":"STATUS","phase":"OVH_MODEL_PREFILL","reason":f"Processing {input_tokens} context tokens with the resident model."}\n'
        '        if guarded_turn:\n'
        '            yield {"type":"STATUS","phase":"OVH_GUARDED_GENERATION","reason":"Generating a candidate; validation runs before release."}')
    s=replace_once(s,'    yield {"type":"DIAGNOSTIC","trace":_diagnostic_trace(history,user_profile,custom_assistant_profile)}',
        '    yield {"type":"STATUS","phase":"OVH_INTENT_READY","reason":"Reading your request and conversation context."}\n'
        '    yield {"type":"DIAGNOSTIC","trace":_diagnostic_trace(history,user_profile,custom_assistant_profile)}')
    ast.parse(s)
    return s

def patch_ui(s):
    if "OVH_PROGRESS_V4" in s:return s
    anchor='      const activityLabelsV238={'
    s=replace_once(s,anchor,anchor+r'''
        // OVH_PROGRESS_V4: genuine transport/engine milestones, not answer tokens.
        OVH_INTENT_READY:"Reading your request",OVH_CONTEXT_PREP:"Preparing relevant context",
        OVH_PREFILL_PROFILE:"Selected response context",OVH_TOKENIZER_CACHE:"Context tokenized",
        OVH_MODEL_PREFILL:"Processing context with the model",OVH_GUARDED_GENERATION:"Generating and checking code",
        LOADING:"Connecting to resident model",
''')
    s=replace_once(s,'        const message=String(g.text||"").trim()?"Still responding":"Preparing response";',
        r'''        const latestPhase=String((g.status||[]).at(-1)?.phase||g.phase||"CONNECTING").toUpperCase();
        const message=String(g.text||"").trim()?"Writing the response":
          ({CONNECTING:"Sending your message",QUEUED:"Message received; awaiting processing",
            OVH_INTENT_READY:"Reading your request",OVH_CONTEXT_PREP:"Selecting relevant context",
            OVH_MODEL_PREFILL:"Processing context before the first answer token",
            OVH_GUARDED_GENERATION:"Generating and validating the candidate before release",
            CANDIDATE_ATTEMPT:"Checking the generated candidate",
            RESOURCE_ALLOCATED:"Inference resources ready"}[latestPhase]||activityNameV238(latestPhase));
''')
    return s



def patch_v5(s):
    s=patch_v4(s)
    if "OVH_ADAPTIVE_CONTEXT_V5" in s:return s
    # Output constraints alone are not a reason for the full engineering profile.
    s=replace_once(s,'("respond","answer","explain","confirm","decline","correct","continue")',
        '("respond","answer","explain","confirm","decline","correct","continue","translate","compare","calculate")')
    s=replace_once(s,'if cognition.get("detailMode")=="expanded" or cognition.get("requestedCount") or cognition.get("preserveConstraint"):',
        'if cognition.get("detailMode")=="expanded" or cognition.get("preserveConstraint"):')
    # Support bounded nontechnical numbered lists without authorizing deliverables.
    s=replace_once(s,'if cognition.get("sourcePreference")!="unspecified" or cognition.get("deliverable")!="none":',
        'if cognition.get("sourcePreference")!="unspecified" or cognition.get("deliverable") not in ("none","unspecified"):')
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V5: retain explicit response shape on compact turns.
    if compact_kind=="conversation":
        if response_cognition.get("outputOnly"):
            system+="\nReturn only the requested answer or artifact, with no introduction or follow-up."
        if response_cognition.get("requestedCount"):
            system+="\nReturn exactly "+str(response_cognition["requestedCount"])+" requested items."
        if response_cognition.get("detailMode")=="compact":
            system+="\nKeep the answer brief and complete."
        system+="\nIf the user corrects an earlier fact, the latest explicit user statement overrides older ones. If the information is absent, say so without inventing it."
''' + anchor)
    ast.parse(s)
    return s



def patch_v6(s):
    s=patch_v5(s)
    if "OVH_ADAPTIVE_CONTEXT_V6" in s:return s
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V6: output fidelity and conversational economy.
    if compact_kind in ("conversation","social"):
        system+="\nDo not add generic follow-up questions, offers, or requests for elaboration simply to prolong the chat. Ask only when necessary or when the user clearly invites a question. Brief reactions and humor can stand alone."
    if compact_kind=="conversation" and response_cognition.get("operation")=="translate":
        system+="\nFor a translation-only request, output the translated text itself, without quotation marks added merely as an envelope, language labels, Markdown fences or commentary. Preserve meaningful quotation marks within the source."
''' + anchor)
    ast.parse(s)
    return s


def patch_v7(s):
    s=patch_v6(s)
    if "OVH_ADAPTIVE_CONTEXT_V7" in s:return s
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V7: ground conversational recall in recent user turns.
    if history and not programming.get("codingTask") and not cognition_is_external(response_cognition):
        system+="\nFor conversational questions about the user, read the recent user messages first. A fact the user just supplied is available evidence, not a request to access external records. Answer from the newest explicit user statement; do not confuse assistant guesses with user facts. Do not infer a location, employer type, fictional setting or other details merely from a name. If only the name is known, give only the name. A correction replaces the earlier fact. If no user statement supports the answer, say that it has not been supplied; do not invent one."
''' + anchor)
    # The existing cognition source-preference contract is sufficient; do not
    # intercept explicitly sourced requests or alter tools, history or routing.
    s=replace_once(s,"def generate_events(payload):",'''def cognition_is_external(cognition):
    return cognition.get("sourcePreference") not in ("unspecified", None)

def generate_events(payload):''')
    ast.parse(s)
    return s


def patch_v8(s):
    s=patch_v7(s)
    if "OVH_ADAPTIVE_CONTEXT_V8" in s:return s
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V8: distinguish enduring facts from temporary state.
    if history and not programming.get("codingTask") and not cognition_is_external(response_cognition):
        system+="\nInterpret ordinary conversational implications. Distinguish a person's employer or regular workplace from their current physical location and the time their next shift begins. Waiting to go to work, being off duty, or starting a shift later does not imply unemployment, a new job, or an unknown employer. For a simple recall question, answer the relevant fact directly; do not invent qualifications or contradict the user's statement. If a user mentions a workplace without explicitly giving a role, location, or industry, do not guess those details."
''' + anchor)
    ast.parse(s)
    return s


def patch_v9(s):
    s=patch_v8(s)
    if "OVH_ADAPTIVE_CONTEXT_V9" in s:return s
    helper=r'''
def _ovh_workplace_evidence(prompt,history):
    """Transient, conservative user-turn evidence for simple workplace recall."""
    q=" ".join(str(prompt).split())
    if not re.fullmatch(r"(?:(?:thanks|thank you)[,!. ]+)?(?:(?:can|could|would) you (?:please )?tell me )?(?:where (?:do i|i) work(?: at)?(?: now| currently)?|who (?:do i|i) work for(?: now| currently)?)[?.! ]*",q,re.I):
        return None
    for turn in reversed(history[-24:]):
        if turn.get("role")!="user":
            continue
        body=str(turn.get("content") or turn.get("text") or "")
        # A later departure, uncertain claim, or changed job blocks stale recall.
        if re.search(r"\b(?:i (?:quit|resigned|left my job|lost my job|changed jobs|got fired|got a new job|no longer work|do not work|don't work|might work|may work|used to work)|i(?:'m| am) (?:unemployed|not working there))\b",body,re.I):
            return None
        statements=re.split(r"[.!?]\s+|\n+",body)
        for statement in reversed(statements):
            m=re.fullmatch(r"\s*(?:actually[, ]+)?(?:i (?:currently |now )?work (?:at|for)|(?:i(?:'m| am) )?waiting (?:for work|to go to work) at)\s+(.+?)\s*[.!?]?\s*",statement,re.I)
            if not m:
                continue
            name=re.sub(r"\s+(?:now|currently|today|tomorrow|tonight|in (?:about |around |roughly )?(?:an?|\d+|one|two|three|four|five|six|seven|eight|nine|ten|half)(?:\s+(?:and a half|an?))?\s+(?:hours?|minutes?))\s*$","",m.group(1),flags=re.I).strip(" .")
            if not re.fullmatch(r"[\w][\w &'’.-]{0,79}",name) or re.search(r"\b(?:but|because|maybe|if|until|and i|or|not|used to)\b",name,re.I):
                return None
            return name
    return None

'''
    s=replace_once(s,"def generate_events(payload):",helper+"def generate_events(payload):")
    anchor='    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    s=replace_once(s,anchor,r'''
    # OVH_ADAPTIVE_CONTEXT_V9: resolve the evidence before asking the model to verbalize it.
    if history and not programming.get("codingTask") and not cognition_is_external(response_cognition) and not any(payload.get(k) for k in ("onlineContext","archiveEvidence","privateHistoryIntent","projectThreadEvidence","attachments","uploadedFiles","forgeContext","githubAction")):
        workplace=_ovh_workplace_evidence(prompt,history)
        if workplace is not None:
            system+="\nCURRENT TURN EVIDENCE (from the user's own recent statement; not external records): "+json.dumps({"relation":"regular workplace","name":workplace},ensure_ascii=False)+". The user's question asks for the workplace name, not whether a shift is in progress. Answer in one direct sentence stating that workplace. Do not add employment-status, timing, or geographic claims."
''' + anchor)
    ast.parse(s)
    return s


def patch_memory(s):
    if "OVH_MEMORY_POSTINGS_V1" in s:
        return s
    helper=r'''
# OVH_MEMORY_POSTINGS_V1: exact candidate shortlist, not a new relevance policy.
def _ovh_postings(docs):
    postings={}
    for i,doc in enumerate(docs):
        for term in doc["terms"]:
            postings.setdefault(term,[]).append(i)
    return postings

def _ovh_score(docs,frequencies,query,postings=None):
    count=max(1,len(docs))
    if postings is None:
        candidates=range(len(docs))
    else:
        candidates=sorted({i for w in query for i in postings.get(w,())})
    scored=[]
    for i in candidates:
        doc=docs[i]
        score=sum(math.log1p((count+1)/(1+frequencies[w]))*
                  (2.3 if w in doc["titleTokens"] else 1.0)*
                  (1+min(2,doc["terms"].get(w,0))*.14)
                  for w in query if doc["terms"].get(w))
        if score>=1.3:scored.append((score,doc["timestamp"],doc))
    scored.sort(key=lambda v:(v[0],v[1]),reverse=True)
    return scored

'''
    s=replace_once(s,"def _build(owner,token):",helper+"def _build(owner,token):")
    s=replace_once(s,'        for entry in docs: freq.update(entry["terms"].keys())',
        '        for entry in docs: freq.update(entry["terms"].keys())\n        postings=_ovh_postings(docs)')
    s=replace_once(s,'"docs":docs,"frequency":freq}', '"docs":docs,"frequency":freq,"postings":postings}')
    s=replace_once(s,'        frequencies=state["frequency"]','        frequencies=state["frequency"]\n        postings=state.get("postings")')
    start=s.index("    count=max(1,len(docs))",s.index("def retrieve("))
    end=s.index("    if not scored:return",start)
    s=s[:start]+"    scored=_ovh_score(docs,frequencies,query,postings)\n"+s[end:]
    s=replace_once(s,"        hits=sum(min(2,_terms(text[:2000]).count(k)) for k in keywords)",
        "        terms=Counter(_terms(text[:2000]))\n        hits=sum(min(2,terms[k]) for k in keywords)")
    ast.parse(s)
    return s

def verify_local():
    # No imported account history, credentials, or user prompt contents in receipts.
    program=r'''
from lfm2_700m_engine import _OVHRequestTokenModel,_ovh_small_code,_candidate_structure_check,_ovh_conversation_profile,_ovh_workplace_evidence
from response_cognition import classify_response_cognition
from brain_programming import programming_intent
from chatgpt_account_memory import _ovh_postings,_ovh_score
from collections import Counter
import time,json
class Fake:
    def __init__(self): self.calls=0
    def tokenize(self,t,add_bos=False):
        self.calls+=1
        return list(t)+([0] if add_bos else [])
f=Fake(); m=_OVHRequestTokenModel(f)
assert m.tokenize(b"abc")==[97,98,99]
assert m.tokenize(b"abc")==[97,98,99]
assert m.tokenize(b"abc",True)==[97,98,99,0]
assert m.hits==1 and f.calls==2
assert _OVHRequestTokenModel(f).tokenize(b"abc")==[97,98,99] and f.calls==3
p="Write a Python function double(x) that returns x multiplied by 2. Return only code."
intent=programming_intent(p,[],[],{})
assert _ovh_small_code(p,intent,{},[]), ("Standalone code profile not selected", {k:bool(v) for k,v in intent.items()}, intent.get("behaviorLedger"), intent.get("repairConstraints"))
for key in ("failureEvidence","canonicalCarry","artifactContinuation","artifactMutationRequested"):
    assert not _ovh_small_code(p,dict(intent,**{key:True}),{},[])
assert not _ovh_small_code(p,intent,{"archiveEvidence":"fixture"},[])
assert not _ovh_small_code(p,intent,{},[{"role":"user","content":"previous"}])
assert not _ovh_small_code("Fix the existing Python function",intent,{},[])
assert not _ovh_small_code("Create a simple HTML application",intent,{},[])
assert _candidate_structure_check("\x60\x60\x60python\ndef double(x):\n    return x*2\n\x60\x60\x60",intent,[])["status"]=="PASS"
assert _candidate_structure_check("No candidate",intent,[])["status"]=="REJECT"

h=[{"role":"user","content":"Hey"},{"role":"assistant","content":"Hey, how are you doing?"}]
for p2 in ("Doing fine I see your inference speed is pretty on point","I had a pretty good day at work","That was actually pretty funny","Can you explain why the sky is blue?"):
    i2=programming_intent(p2,h,[],{})
    assert _ovh_conversation_profile(p2,classify_response_cognition(p2,h,i2),i2,{},h), p2
for p2 in ("Find the latest news","Write a Python function","Remember what we talked about yesterday","Explain more in depth"):
    i2=programming_intent(p2,h,[],{})
    assert not _ovh_conversation_profile(p2,classify_response_cognition(p2,h,i2),i2,{},h),p2
assert not _ovh_conversation_profile("Hey",classify_response_cognition("Hey",h,{}),{},{"archiveEvidence":"fixture"},h)
# Evidence selection is independent of model inference and never reads assistant guesses.
def usr(s): return {"role":"user","content":s}
def bot(s): return {"role":"assistant","content":s}
q="Thank you can you tell me where I work at now"
h=[usr("Doing great! Waiting for work at Northstar Lantern in about an hour"),bot("Have a good shift.")]
assert _ovh_workplace_evidence(q,h)=="Northstar Lantern"
assert _ovh_workplace_evidence("Where do I work now?",h+[usr("Actually I work at Copper Harbor now. My next shift begins tomorrow.")])=="Copper Harbor"
assert _ovh_workplace_evidence("Where do I work?",[usr("I work at Silver Finch. My shift starts in two hours.")])=="Silver Finch"
assert _ovh_workplace_evidence(q,[bot("You work at Northstar Lantern.")]) is None
assert _ovh_workplace_evidence(q,h+[usr("I quit my job.")]) is None
assert _ovh_workplace_evidence(q,h+[usr("I might work at Silver Finch.")]) is None
assert _ovh_workplace_evidence(q,[usr("My friend works at Silver Finch.")]) is None
assert _ovh_workplace_evidence("Where am I physically right now?",h) is None
assert _ovh_workplace_evidence("Write code to show where I work",h) is None
print("SWRLZ_GROUNDING_EVIDENCE_FIXTURES_OK")
docs=[{"id":i,"timestamp":i%31,"terms":{"common":2,"term"+str(i%401):1},
       "titleTokens":{"term"+str(i%401)}} for i in range(12000)]
freq=Counter(w for d in docs for w in d["terms"])
post=_ovh_postings(docs)
for q in (["term31"],["term2","term3"],["common"],["absent"],["common","term19"]):
    assert _ovh_score(docs,freq,q)==_ovh_score(docs,freq,q,post)
q=["term31"]
t=time.perf_counter()
for _ in range(20): _ovh_score(docs,freq,q)
old=time.perf_counter()-t
t=time.perf_counter()
for _ in range(20): _ovh_score(docs,freq,q,post)
new=time.perf_counter()-t
print("SWRLZ_LOCAL_REGRESSION_OK "+json.dumps({"tokenizerHits":m.hits,
    "memoryFixtureDocs":len(docs),"matchingDocs":len(post[q[0]]),
    "fullScanMs":round(old*50,3),"indexedMs":round(new*50,3)}))
'''
    p=subprocess.run([PYTHON,"-c",program],cwd=PREVIEW,timeout=60,capture_output=True,text=True)
    print(p.stdout,file=__import__("sys").stderr,flush=True)
    if p.returncode:
        print(p.stderr[-3500:],file=__import__("sys").stderr,flush=True)
        raise RuntimeError("Synthetic local regression failed")

def cpu_receipt():
    # Observe only. Inference unit has separate administrative authority.
    try:
        with urllib.request.urlopen("http://127.0.0.1:16947/props",timeout=5) as r:
            props=json.load(r)
        settings=props.get("default_generation_settings") or {}
        safe={k:settings[k] for k in ("n_ctx","n_batch","n_ubatch","n_threads","n_threads_batch") if k in settings}
        help_text=subprocess.check_output(
            ["/srv/swrlz/runtime/llama.cpp/build/bin/llama-server","--help"],
            stderr=subprocess.STDOUT,text=True,timeout=15)
        defaults=[line.strip() for line in help_text.splitlines() if re.match(r"\s*-b,|\s*-ub,",line)][:4]
        print("SWRLZ_CPU_OBSERVATION "+json.dumps({"reportedSettings":safe,"binaryDefaults":defaults,
            "changed":False,"reason":"inference restart outside preview gate"}),file=__import__("sys").stderr,flush=True)
    except Exception as e:
        print("SWRLZ_CPU_OBSERVATION unavailable "+type(e).__name__,file=__import__("sys").stderr,flush=True)


def write_atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(data)
    try:
        os.chmod(temp, path.stat().st_mode & 0o777)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def health():
    with urllib.request.urlopen("http://127.0.0.1:16947/health", timeout=3) as r:
        assert json.load(r)["status"] == "ok"
    with urllib.request.urlopen("http://127.0.0.1:8766/api/hf/models", timeout=3) as r:
        models = json.load(r)["models"]
        assert any(m["available"] and m["model_id"] == "700m" for m in models)
    with urllib.request.urlopen("http://127.0.0.1:8766/", timeout=3) as r:
        assert r.status == 200

def restart():
    subprocess.run(["/usr/bin/sudo", "-n", "/usr/bin/systemctl", "restart", UNIT], check=True, timeout=45)
    for _ in range(20):
        try:
            health()
            return
        except Exception:
            time.sleep(1)
    raise RuntimeError("Preview health failed")


def probe(label,prompt,expected,session=None,check=None,min_history=0,expect_native_ack=False):
    import http.cookiejar
    import urllib.parse
    import uuid
    base="http://127.0.0.1:8766"
    opener,tid=session or (urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())),"ovh-perf-"+str(uuid.uuid4()))
    rid=str(uuid.uuid4())
    body={"modelId":"700m","prompt":prompt,"threadId":tid,
          "requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
    started=time.monotonic()
    req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(body).encode(),
                              headers={"Content-Type":"application/json"},method="POST")
    with opener.open(req,timeout=15) as r:
        if r.status!=202: raise RuntimeError("Probe not accepted")
        r.read()
    first=None; parts=[]; terminal=None; tokens=None; profile=None; cache=None; progress=None; phases=[]; native_ack=None; classifier_evidence=[]
    with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=90) as r:
        for raw in r:
            if time.monotonic()-started>100: raise RuntimeError("Probe deadline")
            try: event=json.loads(raw)
            except ValueError: continue
            kind=event.get("type")
            if kind=="STATUS":
                phases.append(event.get("phase"))
                if event.get("phase")=="CLASSIFIER_EVIDENCE":
                    classifier_evidence.append(str(event.get("reason") or "")[:160])
                if event.get("phase")=="SC_SE_MODEL_ACK" and native_ack is None:
                    native_ack=round(time.monotonic()-started,3)
                if progress is None and event.get("phase")=="OVH_INTENT_READY": progress=round(time.monotonic()-started,3)
            if kind=="STATUS" and event.get("phase")=="OVH_PREFILL_PROFILE":
                profile=event.get("reason")
            if kind=="STATUS" and event.get("phase")=="OVH_TOKENIZER_CACHE":
                cache=event.get("reason")
            if kind=="CONTEXT": tokens=event.get("estimatedInputTokens")
            if kind=="DELTA":
                piece=str(event.get("text") or "")
                if piece and first is None: first=round(time.monotonic()-started,2)
                parts.append(piece)
            if kind in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):
                terminal=kind;break
    # Station stores CONTEXT in its session projection, not the NDJSON stream.
    with opener.open(base+"/api/lalm_station/sync",timeout=10) as r:
        active=json.load(r).get("activeGeneration") or {}
    if active.get("requestId")!=rid:
        raise RuntimeError("Probe session generation mismatch")
    tokens=(active.get("contextBudget") or {}).get("estimatedInputTokens",tokens)
    receipt={"case":label,"profile":profile,"inputTokens":tokens,"firstVisibleSec":first,
             "totalSec":round(time.monotonic()-started,2),"terminal":terminal,"outputChars":len("".join(parts)),"tokenizerCache":cache,"firstProgressSec":progress}
    print("SWRLZ_PERF_RECEIPT "+json.dumps(receipt,separators=(",",":")),file=__import__("sys").stderr,flush=True)
    if terminal not in ("COMPLETE","COMPLETED") or not parts or first is None:
        # These probes are isolated synthetic guest requests, never account history.
        failed=[str(x.get("reason") or "")[:240] for x in active.get("status",[]) if x.get("phase")=="FAILED"]
        attempts=[{"status":a.get("validationStatus"),"reasons":a.get("validationReasons"),"firstMs":a.get("firstTokenLatencyMs")} for a in active.get("candidateAttempts",[])]
        print("SWRLZ_PROBE_FAILURE "+json.dumps({"case":label,"failure":failed,"attempts":attempts}),file=__import__("sys").stderr,flush=True)
        raise RuntimeError("End-to-end generation failed: "+label)
    if expect_native_ack:
        print("SWRLZ_NATIVE_ACK_DIAGNOSTIC "+json.dumps({"phases":phases[:40],"firstAckSec":native_ack,"profile":profile,"tokens":tokens}),file=__import__("sys").stderr,flush=True)
    # Native recipe-only requests use the deterministic native router, not model prefill.
    if expect_native_ack and "NATIVE_MODEL_ROUTE" in phases:
        answer="".join(parts).strip()
        if first>5 or "cube mesh" not in answer or not any(x.startswith("Native route:") for x in classifier_evidence):
            raise RuntimeError("Native recipe route acceptance failed: "+label)
        if any(x in phases for x in ("GITHUB_STAGE_LOCKED","CREATIVE_MUSIC_STARTED","CODER_AUTO_ROUTE","OVH_GUARDED_GENERATION")):
            raise RuntimeError("Wrong native recipe route: "+label)
        print("SWRLZ_NATIVE_RECIPE_ROUTE_OK",flush=True)
        return
    if (expected is not None and (profile!=expected or not isinstance(tokens,int) or tokens>(2200 if expected=="conversation" else 1800 if label=="code" else 512))) or not isinstance(tokens,int):
        raise RuntimeError("Compact profile budget not verified: "+label)
    if label=="math" and not re.search(r"(?<!\d)4(?!\d)","".join(parts)):
        raise RuntimeError("Arithmetic acceptance failed")
    if not cache or int(cache.split(":")[0])<1:
        raise RuntimeError("Tokenizer cache not verified: "+label)
    if label=="code":
        answer="".join(parts).strip()
        match=re.search(r"\x60{3}(?:python)?\s*\n([\s\S]*?)\x60{3}",answer,re.I)
        code=match.group(1) if match else answer
        tree=ast.parse(code)
        funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="double"]
        if len(funcs)!=1 or [a.arg for a in funcs[0].args.args]!=["x"]:
            raise RuntimeError("Generated code signature failed")
        # Check a tiny expression structurally; never execute model-generated code in deploy account.
        statements=[n for n in funcs[0].body if not (isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str))]
        if len(statements)!=1 or not isinstance(statements[0],ast.Return):
            raise RuntimeError("Generated code shape failed")
        value=statements[0].value
        accepted=[ast.dump(ast.parse(x,mode="eval").body) for x in ("x*2","2*x","x+x")]
        if ast.dump(value) not in accepted:
            raise RuntimeError("Generated code arithmetic failed")
        print("SWRLZ_CODE_STATIC_ACCEPTANCE_OK",file=__import__("sys").stderr,flush=True)
    if expect_native_ack:
        if native_ack is None or native_ack>5 or "SC_SE_MODEL_PREP" not in phases:
            raise RuntimeError("Native model acknowledgement missing or late")
        print("SWRLZ_NATIVE_ACK_RECEIPT "+json.dumps({"firstAckSec":native_ack,"firstAnswerSec":first,"renderWorkerConnected":False}),flush=True)
    if progress is None or "OVH_MODEL_PREFILL" not in phases:
        raise RuntimeError("Missing real progress events: "+label)
    kept=(active.get("contextBudget") or {}).get("historyMessagesKept",0)
    if kept<max(min_history,2 if label=="followup" else 0):
        raise RuntimeError("Multi-turn history lost: "+label)
    if check is not None:
        answer="".join(parts).strip()
        ok=bool(check(answer))
        print("SWRLZ_GROUNDING_RECEIPT "+json.dumps({"case":label,"passed":ok,"historyKept":kept,"answer":answer[:500],"firstSec":first},ensure_ascii=False),file=__import__("sys").stderr,flush=True)
        if not ok: raise RuntimeError("Conversational grounding failed: "+label)
    if first>(85 if label=="code" else 30 if label=="followup" else 45):
        raise RuntimeError("First token latency exceeded 45 seconds: "+label)
    return classifier_evidence

def deploy_route_receipts(rev):
    """Independent observational release. Do not install the pending model-job patch."""
    import runpy
    helpers=runpy.run_path(str(SOURCE/"training/forge-modeling/route_decision_receipts_v1.py"))
    station=PREVIEW/"station.py"
    router=PREVIEW/"model_router.py"
    ui=PREVIEW/"chat/§wyrlz/index.html"
    originals={p:p.read_bytes() for p in (station,router,ui)}
    updates={
        station:helpers["patch_station"](originals[station].decode(),expected_sha="30ae2aa4f477c7842a9b6f9ee453904adf2c1dbc6c5eddbedfe25e60e1c8df3a",live=True).encode(),
        router:helpers["patch_model_router"](originals[router].decode(),expected_sha="d7ccb2d1e9052039abcaea2af51954b3f6c3a587ba42b8df19c32ff66d5512fe").encode(),
        ui:helpers["patch_activity"](originals[ui].decode()).encode(),
    }
    for p,data in updates.items():
        if p.suffix==".py":compile(data,str(p),"exec")
    changed=[]
    try:
        for p,data in updates.items():
            if data==originals[p]:continue
            backup=p.with_name(p.name+".ovh-"+rev[:12]+".bak")
            if not backup.exists():
                with backup.open("xb") as f:f.write(originals[p])
            write_atomic(p,data)
            changed.append(p)
        subprocess.run([PYTHON,"-c","from ovh_chat import app"],cwd=PREVIEW,check=True,timeout=45)
        restart()
        probe("code","Write a Python function double(x) that returns x multiplied by 2. Return only code.","code")
        probe("math","Hey §wyrlz, what is 2 + 2?","math")
        import http.cookiejar,uuid,urllib.parse
        opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        rid=str(uuid.uuid4())
        base="http://127.0.0.1:8766"
        payload={"modelId":"700m","prompt":"Create a native §E cube model. Give a one-sentence construction recipe only.","threadId":"ovh-route-receipt-"+str(uuid.uuid4()),"requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
        req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
        with opener.open(req,timeout=15) as r:
            if r.status!=202:raise RuntimeError("Route probe not accepted")
            r.read()
        receipt=[];phases=[];terminal=None;start=time.monotonic()
        with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=35) as r:
            for raw in r:
                if time.monotonic()-start>45:raise RuntimeError("Route receipt deadline")
                try:e=json.loads(raw)
                except ValueError:continue
                if e.get("type")=="STATUS":
                    phase=str(e.get("phase") or "")
                    phases.append(phase)
                    if phase=="ROUTE_DECISION":
                        receipt.append(str(e.get("reason") or "")[:2200])
                if e.get("type") in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):
                    terminal=e["type"];break
        # Observe the known failure, do not remove or bypass its authorization.
        print("SWRLZ_ROUTE_LIVE_PROBE "+json.dumps({"phases":phases[:40],"receipt":receipt[:20],"terminal":terminal}),file=__import__("sys").stderr,flush=True)
        if terminal not in ("COMPLETE","COMPLETED") or "GITHUB_STAGE_LOCKED" not in phases:
            raise RuntimeError("Existing GitHub lock behavior changed or unavailable")
        if not any("Ingress:" in x and "matched:" in x for x in receipt):
            raise RuntimeError("Ingress predicate receipt missing")
        if not any("worker assignment L" in x for x in receipt):
            raise RuntimeError("Actual worker branch receipt missing")
        with opener.open(base+"/chat/%C2%A7wyrlz/",timeout=10) as r:
            html=r.read(4*1024*1024)
        if b"SWRLZ_ROUTE_ACTIVITY_V1" not in html:
            raise RuntimeError("Live route activity label missing")
        print("SWRLZ_ROUTE_RECEIPTS_LIVE_OK",flush=True)
    except Exception:
        for p in reversed(changed):write_atomic(p,originals[p])
        if changed:restart()
        raise
    print(rev,flush=True)

def deploy_classifier_evidence(rev):
    """Extend existing route receipts without changing routing policy."""
    import hashlib,runpy,http.cookiejar,uuid,urllib.parse
    helper_source=SOURCE/"training/forge-modeling/swrlz_classifier_receipts.py"
    helpers=runpy.run_path(str(helper_source))
    station=PREVIEW/"station.py"
    ui=PREVIEW/"chat/§wyrlz/index.html"
    module=PREVIEW/"swrlz_classifier_receipts.py"
    original={}; updates={}; coverage={}
    def remember(p):
        if p not in original:
            original[p]=p.read_bytes() if p.exists() else None
        return original[p]
    def stage(p,value):
        remember(p)
        updates[p]=value.encode() if isinstance(value,str) else value
    # Observe regex and literal membership in existing classifier modules.
    # Do not instrument unrelated GitHub authorization or API functions.
    for name in ("brain_programming.py","music_structure.py","online_tools.py","github_connection.py"):
        p=PREVIEW/name
        if not p.is_file():
            coverage[name]="missing"
            continue
        before=remember(p).decode()
        only={"is_github_conversation","is_github_command","explicit_repo_request"} if name=="github_connection.py" else None
        after,count=helpers["patch_match_sites"](before,p.stem,only)
        coverage[name]={"matchSites":count}
        stage(p,after)
    total_calls=0;music_branches=0
    for name,functions in (("model_router.py",{"dispatch"}),("lfm2_700m_engine.py",{"generate_events"}),("qwen_coder_engine.py",{"generate_events"})):
        p=PREVIEW/name
        if not p.is_file():
            coverage[name]="missing"
            continue
        before=remember(p).decode()
        after,counts=helpers["patch_generator"](before,functions,p.stem)
        # If a classifier is local to the generator module, observe its match
        # sites too, but never wrap unrelated model execution logic.
        after,local_matches=helpers["patch_match_sites"](after,p.stem,set(helpers["CLASSIFIERS"]))
        coverage[name]={**counts,"localMatchSites":local_matches}
        total_calls+=counts["calls"];music_branches+=counts["musicBranches"]
        stage(p,after)
    if not total_calls or not music_branches:
        raise RuntimeError("Actual classifier assignment / music branch not found")
    if coverage.get("brain_programming.py")=="missing":
        raise RuntimeError("Programming classifier source missing")
    station_source=remember(station).decode()
    if "SWRLZ_ROUTE_STATUS_V1" not in station_source:
        raise RuntimeError("Previous routing receipt deployment missing")
    stage(station,helpers["patch_station_bridge"](station_source))
    stage(ui,helpers["patch_activity"](remember(ui).decode()))
    stage(module,helper_source.read_bytes())
    print("SWRLZ_CLASSIFIER_COVERAGE "+json.dumps(coverage),file=__import__("sys").stderr,flush=True)
    for p,data in updates.items():
        if p.suffix==".py":
            compile(data,str(p),"exec")
        if p.is_symlink():
            raise RuntimeError("Unexpected symlink in classifier deployment")
    changed=[]
    try:
        for p,data in updates.items():
            if data==original[p]:
                continue
            if original[p] is None:
                with p.open("xb") as out:
                    out.write(data)
                os.chmod(p,0o644)
            else:
                backup=p.with_name(p.name+".ovh-"+rev[:12]+".bak")
                if not backup.exists():
                    with backup.open("xb") as out:
                        out.write(original[p])
                write_atomic(p,data)
            changed.append(p)
        subprocess.run([PYTHON,"-c","from ovh_chat import app"],cwd=PREVIEW,check=True,timeout=45)
        restart()
        code=probe("code","Write a Python function double(x) that returns x multiplied by 2. Return only code.","code")
        math=probe("math","Hey §wyrlz, what is 2 + 2?","math")
        receipts=code+math
        print("SWRLZ_CLASSIFIER_LIVE_PROBE "+json.dumps({"code":code[:25],"math":math[:25]}),file=__import__("sys").stderr,flush=True)
        if not any("Programming: codingTask=" in r for r in receipts):
            raise RuntimeError("Programming classifier evidence missing")
        if not any("Music policy:" in r for r in receipts):
            raise RuntimeError("Music policy evidence missing")
        # GitHub lock is intentionally retained; observe the original trigger.
        opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        rid=str(uuid.uuid4());base="http://127.0.0.1:8766"
        payload={"modelId":"700m","prompt":"Create a native §E cube model. Give a one-sentence construction recipe only.","threadId":"ovh-classifier-"+str(uuid.uuid4()),"requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
        req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
        with opener.open(req,timeout=15) as r:
            if r.status!=202:
                raise RuntimeError("Classifier ingress probe not accepted")
            r.read()
        github=[];phases=[];terminal=None
        with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=30) as r:
            for raw in r:
                try:e=json.loads(raw)
                except ValueError:continue
                if e.get("type")=="STATUS":
                    phases.append(e.get("phase"))
                    if e.get("phase")=="CLASSIFIER_EVIDENCE":
                        github.append(str(e.get("reason") or "")[:160])
                if e.get("type") in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):
                    terminal=e["type"];break
        print("SWRLZ_CLASSIFIER_INGRESS_PROBE "+json.dumps({"phases":phases[:40],"evidence":github[:25],"terminal":terminal}),file=__import__("sys").stderr,flush=True)
        if terminal not in ("COMPLETE","COMPLETED") or "GITHUB_STAGE_LOCKED" not in phases or not any("github-continuation:" in r for r in github):
            raise RuntimeError("Existing ingress decision not preserved or not observed")
        with opener.open(base+"/chat/%C2%A7wyrlz/",timeout=10) as r:
            if b"SWRLZ_CLASSIFIER_EVIDENCE_V1" not in r.read(4*1024*1024):
                raise RuntimeError("Classifier evidence activity label missing")
        print("SWRLZ_CLASSIFIER_EVIDENCE_LIVE_OK",flush=True)
    except Exception:
        for p in reversed(changed):
            if original[p] is None:
                p.unlink(missing_ok=True)
            else:
                write_atomic(p,original[p])
        if changed:
            restart()
        raise
    print(rev,flush=True)

def deploy_native_route_correction(rev):
    """Correct asset routing without claiming unconnected model-worker capability."""
    import sys,runpy,http.cookiejar,uuid,urllib.parse
    helper_dir=SOURCE/"training/forge-modeling"
    sys.path.insert(0,str(helper_dir))
    helpers=runpy.run_path(str(helper_dir/"swrlz_native_route.py"))
    station=PREVIEW/"station.py"
    ui=PREVIEW/"chat/§wyrlz/index.html"
    module=PREVIEW/"swrlz_native_route.py"
    evidence=PREVIEW/"swrlz_classifier_receipts.py"
    music=PREVIEW/"music_structure.py"
    router=PREVIEW/"model_router.py"
    github=PREVIEW/"github_connection.py"
    originals={p:p.read_bytes() if p.exists() else None for p in (ui,module,evidence,music,router,github)}
    if b"SWRLZ_ROUTE_STATUS_V1" not in station.read_bytes() or originals[evidence] is None:
        raise RuntimeError("Existing live route diagnostics unavailable")
    updates={
        module:(helper_dir/"swrlz_native_route.py").read_bytes(),
        evidence:(helper_dir/"swrlz_classifier_receipts.py").read_bytes(),
        music:helpers["patch_music"](originals[music].decode()).encode(),
        github:helpers["patch_github"](originals[github].decode()).encode(),
        router:helpers["patch_router"](originals[router].decode()).encode(),
        ui:helpers["patch_ui"](originals[ui].decode()).encode(),
    }
    for p,data in updates.items():
        if p.is_symlink():
            raise RuntimeError("Unexpected symlink")
        if p.suffix==".py":compile(data,str(p),"exec")
    changed=[]
    try:
        for p,data in updates.items():
            if data==originals[p]:continue
            if originals[p] is None:
                with p.open("xb") as out:out.write(data)
                os.chmod(p,0o644)
            else:
                backup=p.with_name(p.name+".ovh-"+rev[:12]+".bak")
                if not backup.exists():
                    with backup.open("xb") as out:out.write(originals[p])
                write_atomic(p,data)
            changed.append(p)
        # Test actual imported music classifier and continuation gate, not mocks.
        smoke="""from music_structure import creative_music_transform_request as music
from github_connection import is_github_conversation as github
from swrlz_native_route import native_intent
p='Create an original legendary weapon called Eclipse Sovereign. Use native §E geometry and render editable JSON.'
assert native_intent(p)
assert not music(p)
assert not github(p)
assert music('Create an original song with a chorus')
assert not native_intent('Write a Python script to create a 3D model')
print('SWRLZ_NATIVE_ACTUAL_CLASSIFIER_OK')
"""
        subprocess.run([PYTHON,"-c",smoke],cwd=PREVIEW,check=True,timeout=45)
        subprocess.run([PYTHON,"-c","from ovh_chat import app"],cwd=PREVIEW,check=True,timeout=45)
        restart()
        probe("code","Write a Python function double(x) that returns x multiplied by 2. Return only code.","code")
        probe("math","Hey §wyrlz, what is 2 + 2?","math")
        base="http://127.0.0.1:8766"
        def native_probe(label,prompt,required):
            opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            rid=str(uuid.uuid4())
            payload={"modelId":"700m","prompt":prompt,"threadId":"ovh-native-route-"+str(uuid.uuid4()),"requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
            started=time.monotonic()
            req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
            with opener.open(req,timeout=15) as r:
                if r.status!=202:raise RuntimeError("Native probe not accepted")
                r.read()
            phases=[];parts=[];first=None;terminal=None;matches=[]
            with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=30) as r:
                for raw in r:
                    if time.monotonic()-started>40:raise RuntimeError("Native route probe deadline")
                    try:e=json.loads(raw)
                    except ValueError:continue
                    if e.get("type")=="STATUS":
                        phases.append(e.get("phase"))
                        if e.get("phase")=="CLASSIFIER_EVIDENCE" and str(e.get("reason","")).startswith("Native "):
                            matches.append(str(e["reason"])[:160])
                    if e.get("type")=="DELTA":
                        piece=str(e.get("text") or "")
                        if piece and first is None:first=round(time.monotonic()-started,3)
                        parts.append(piece)
                    if e.get("type") in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):
                        terminal=e["type"];break
            answer="".join(parts)
            print("SWRLZ_NATIVE_ROUTE_LIVE "+json.dumps({"case":label,"phases":phases[:55],"firstTextSec":first,"terminal":terminal,"matchedEvidence":matches,"outputChars":len(answer)}),file=sys.stderr,flush=True)
            if terminal not in ("COMPLETE","COMPLETED") or first is None or first>5:
                raise RuntimeError("Native route did not promptly complete: "+label)
            if "NATIVE_MODEL_ROUTE" not in phases or any(x in phases for x in ("GITHUB_STAGE_LOCKED","CREATIVE_MUSIC_STARTED","CODER_AUTO_ROUTE","OVH_GUARDED_GENERATION")):
                raise RuntimeError("Wrong model route: "+label)
            if not all(x in answer for x in required):
                raise RuntimeError("Native route answer contract failed: "+label)
        native_probe("cube-recipe","Create a native §E cube model. Give a one-sentence construction recipe only.",["cube mesh"])
        native_probe("eclipse","Create an original legendary weapon called Eclipse Sovereign, a two-handed fantasy sword with curved obsidian blades. Use our native §E model-production format and rendering capabilities. Construct actual custom 3D geometry with UV textures. Render the actual generated model directly inside this chat. Preserve the final model as valid, editable §E native JSON. Do not use Blender or external rendering engines. Execute the production workflow.",["I understand","not connected","not created or rendered"])
        with urllib.request.urlopen(base+"/chat/%C2%A7wyrlz/",timeout=10) as r:
            if b"SWRLZ_NATIVE_ROUTE_V3_UI" not in r.read(4*1024*1024):
                raise RuntimeError("Live native activity label missing")
        print("SWRLZ_NATIVE_ROUTE_CORRECTION_LIVE_OK",flush=True)
    except Exception:
        for p in reversed(changed):
            if originals[p] is None:p.unlink(missing_ok=True)
            else:write_atomic(p,originals[p])
        if changed:restart()
        raise
    print(rev,flush=True)

def patch_composer_double_enter(source):
    old="      prompt.addEventListener(\"keydown\",e=>{\n        if(e.key!==\"Enter\"||e.shiftKey)return;\n        const shortcut=e.ctrlKey||e.metaKey;\n        if(settingsState.general.enterToSend||shortcut){e.preventDefault();commitDraftFromPrompt();}\n      });"
    new="      // SWRLZ_DOUBLE_ENTER_V1\n      let enterStamp=0,enterExpected=null,enterCursor=-1;\n      function resetEnterPair(){enterStamp=0;enterExpected=null;enterCursor=-1;}\n      prompt.addEventListener(\"blur\",resetEnterPair);\n      prompt.addEventListener(\"compositionstart\",resetEnterPair);\n      prompt.addEventListener(\"input\",()=>{\n        if(enterExpected!==null&&(prompt.value!==enterExpected||prompt.selectionStart!==enterCursor||prompt.selectionEnd!==enterCursor))resetEnterPair();\n      });\n      prompt.addEventListener(\"keydown\",e=>{\n        if(e.key!==\"Enter\"){resetEnterPair();return;}\n        if(e.isComposing||e.keyCode===229){resetEnterPair();return;}\n        if(e.repeat){e.preventDefault();return;}\n        if(e.shiftKey||e.altKey){resetEnterPair();return;}\n        if(e.ctrlKey||e.metaKey){resetEnterPair();e.preventDefault();commitDraftFromPrompt();return;}\n        const now=performance.now(),start=prompt.selectionStart,end=prompt.selectionEnd;\n        if(settingsState.general.enterToSend&&enterExpected!==null&&now-enterStamp<=450&&prompt.value===enterExpected&&start===enterCursor&&end===enterCursor&&prompt.value.trim()){\n          resetEnterPair();e.preventDefault();commitDraftFromPrompt();return;\n        }\n        resetEnterPair();\n        if(settingsState.general.enterToSend&&prompt.value.trim()&&prompt.value.length-(end-start)<prompt.maxLength){\n          enterStamp=now;enterExpected=prompt.value.slice(0,start)+\"\\n\"+prompt.value.slice(end);enterCursor=start+1;\n        }\n        // First Enter is always the browser's native newline; no delayed send.\n      });"
    if "SWRLZ_DOUBLE_ENTER_V1" not in source:
        live_old="      prompt.addEventListener(\"keydown\",e=>{\n        if(e.key!==\"Enter\"||e.shiftKey)return;\n        // IME confirmation (including Android/Gboard and legacy keyCode 229)\n        // must never submit a draft, even when Enter-to-send is enabled.\n        if(e.isComposing||e.keyCode===229){uiCamera(\"composer-ime-enter-preserved\",{input:\"composition\"});return;}\n        const shortcut=e.ctrlKey||e.metaKey;\n        if(settingsState.general.enterToSend||shortcut){e.preventDefault();commitDraftFromPrompt();}\n      });"
        live_new="      // SWRLZ_DOUBLE_ENTER_V1\n      let enterStamp=0,enterExpected=null,enterCursor=-1;\n      function resetEnterPair(){enterStamp=0;enterExpected=null;enterCursor=-1;}\n      prompt.addEventListener(\"blur\",resetEnterPair);\n      prompt.addEventListener(\"compositionstart\",resetEnterPair);\n      prompt.addEventListener(\"input\",()=>{\n        if(enterExpected!==null&&(prompt.value!==enterExpected||prompt.selectionStart!==enterCursor||prompt.selectionEnd!==enterCursor))resetEnterPair();\n      });\n      prompt.addEventListener(\"keydown\",e=>{\n        if(e.key!==\"Enter\"){resetEnterPair();return;}\n        if(e.isComposing||e.keyCode===229){resetEnterPair();uiCamera(\"composer-ime-enter-preserved\",{input:\"composition\"});return;}\n        if(e.repeat){e.preventDefault();return;}\n        if(e.shiftKey||e.altKey){resetEnterPair();return;}\n        if(e.ctrlKey||e.metaKey){resetEnterPair();e.preventDefault();commitDraftFromPrompt();return;}\n        const now=performance.now(),start=prompt.selectionStart,end=prompt.selectionEnd;\n        if(settingsState.general.enterToSend&&enterExpected!==null&&now-enterStamp<=450&&prompt.value===enterExpected&&start===enterCursor&&end===enterCursor&&prompt.value.trim()){\n          resetEnterPair();e.preventDefault();commitDraftFromPrompt();return;\n        }\n        resetEnterPair();\n        if(settingsState.general.enterToSend&&prompt.value.trim()&&prompt.value.length-(end-start)<prompt.maxLength){\n          enterStamp=now;enterExpected=prompt.value.slice(0,start)+\"\\n\"+prompt.value.slice(end);enterCursor=start+1;\n        }\n        // First Enter is always the browser's native newline; no delayed send.\n      });"
        if source.count(live_old)==1 and source.count(old)==0:
            source=replace_once(source,live_old,live_new)
        else:
            source=replace_once(source,old,new)
    source=source.replace("Enter to send</div><div class=\"setting-help\">When off, Enter inserts a newline. Ctrl/⌘ + Enter still sends.","Double Enter to send</div><div class=\"setting-help\">Single Enter inserts a newline. Two quick Enters send when enabled. Shift + Enter always inserts a newline. Ctrl/⌘ + Enter still sends.")
    return source

def patch_conversation_refresh(source):
    """Skip identical Station refreshes; leave canonical rendering behavior for real changes."""
    marker="SWRLZ_CHAT_STABLE_REFRESH_V1"
    if marker in source:return source
    anchor="      const renderConversation = thread => {"
    # The clean-room source and the live patch share this exact component.
    # Fail closed rather than patching a drifted message authority.
    required=("const codeViewState=new Map()", "const pinItemCollapsed=new Set()", "let pinRailCollapsed=false", "const renderWorkSurface", "const syncTopEdge")
    missing=[token for token in required if token not in source]
    if missing or source.count(anchor)!=1:
        # The installed UI has additional versioned patches. Do not overwrite
        # or guess its renderer. Deploy the independent packet optimization
        # and report the narrower live scope explicitly.
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"chat-refresh-deferred","missing":missing,"anchorCount":source.count(anchor)}),flush=True)
        return source
    print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"chat-refresh-patched"}),flush=True)
    return replace_once(source,anchor,"      // SWRLZ_CHAT_STABLE_REFRESH_V1 — repeated sync must not recreate verified history.\n      let renderedConversationSnapshot=null;\n      const conversationSnapshot=thread=>{\n        if(!thread)return null;\n        const rows=(thread.messages||[]).map(msg=>{\n          const {text,content,...rest}=msg;\n          return [msg.id,text,typeof content===\"string\"?content:JSON.stringify(content),JSON.stringify(rest)];\n        });\n        const identity=JSON.stringify([thread.id,chatAccountUser?.displayName,chatAccountUser?.email,chatAccountUser?.picture,\n          assistantTemplate.querySelector(\".assistant-name\")?.textContent,pinRailCollapsed,[...pinItemCollapsed].sort()]);\n        return {identity,rows};\n      };\n      const sameConversation=(a,b)=>!!a&&!!b&&a.identity===b.identity&&a.rows.length===b.rows.length&&a.rows.every((row,i)=>row.every((value,k)=>value===b.rows[i][k]));\n      const renderConversation = thread => {\n        const snapshot=conversationSnapshot(thread);\n        if(sameConversation(snapshot,renderedConversationSnapshot)){\n          const visible=messageList.querySelectorAll(\".rendered-message[data-message-id]:not(.station-live-message)\");\n          if(visible.length===snapshot.rows.filter(row=>row[0]).length){\n            syncTopEdge(thread);renderWorkSurface();\n            return;\n          }\n        }\n        renderedConversationSnapshot=snapshot;")

def patch_stop_status_gate(source):
    """Gate only the existing composer's Stop visibility; do not replace its handlers."""
    from html.parser import HTMLParser
    marker="SWRLZ_STOP_STATUS_GATE_V2"
    if marker in source:return source
    if "SWRLZ_STOP_STATUS_GATE_V1" in source:raise RuntimeError("Unexpected older Stop gate")
    class Markup(HTMLParser):
        def __init__(self):
            super().__init__();self.nodes=[]
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if a.get("id"):self.nodes.append((tag,a))
    parsed=Markup();parsed.feed(source)
    nodes=parsed.nodes
    # Discover the actual installed IDs, not a historical inline JS assignment.
    status=[a["id"] for tag,a in nodes if a["id"]=="companionStateLabel"]
    if not status:
        status=[a["id"] for tag,a in nodes if "companion-state-chip" in (a.get("class") or "").split()]
    if not status:
        status=re.findall(r'<(?:span|div)\b[^>]*\bid=["\']([A-Za-z0-9_-]+)["\'][^>]*>\s*idle\s*</(?:span|div)>',source,re.I)
    binding=re.search(r'\b(?:const|let|var)\s+stopButton\s*=\s*document\.getElementById\(\s*["\']([A-Za-z0-9_-]+)["\']\s*\)',source)
    buttons=[a["id"] for tag,a in nodes if tag=="button" and "stop" in a["id"].casefold()]
    bound=[a["id"] for tag,a in nodes if tag=="button" and binding and a["id"]==binding.group(1)]
    stop=bound or buttons
    if len(stop)>1:
        semantic=[a["id"] for tag,a in nodes if tag=="button" and a["id"] in stop and re.search(r'\bstop\b',str(a.get("aria-label") or "")+" "+str(a.get("title") or ""),re.I)]
        if len(semantic)==1:stop=semantic
    if len(status)!=1 or len(stop)!=1 or not all(re.fullmatch(r"[A-Za-z0-9_-]{1,80}",v) for v in status+stop):
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"stop-gate-drift","statusIds":status[:8],"stopIds":stop[:8],"buttonIds":[a["id"] for tag,a in nodes if tag=="button" and re.fullmatch(r"[A-Za-z0-9_-]{1,80}",a["id"])][:40]}),flush=True)
        raise RuntimeError("Stop status gate source drift")
    status_id,stop_id=status[0],stop[0]
    print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"stop-gate-selectors","statusId":status_id,"stopId":stop_id}),flush=True)
    # A CSS-only veto is independent of changes to the installed station logic.
    # Existing native hidden/disabled state and request-scoped cancel stay authoritative.
    style='<style id="swrlz-stop-status-gate-style">[data-swrlz-stop-blocked="true"]{display:none!important}</style>'
    script=r'''/* SWRLZ_STOP_STATUS_GATE_V2 */
(()=>{
"use strict";
const statusId=STATUS_ID,stopId=STOP_ID;
const status=document.getElementById(statusId),stop=document.getElementById(stopId);
if(!status||!stop)return;
let busySince=null,timer=null;
const read=()=>status.textContent.trim().toUpperCase();
let previous=null;
function sync(){
 const state=read(),now=performance.now();
 if(!state||state==="IDLE"){
  busySince=null;clearTimeout(timer);timer=null;stop.dataset.swrlzStopBlocked="true";return;
 }
 if(busySince===null)busySince=now;
 const remaining=3000-(now-busySince);
 stop.dataset.swrlzStopBlocked=remaining>0?"true":"false";
 if(remaining>0&&timer===null)timer=setTimeout(()=>{timer=null;sync();},remaining);
}
new MutationObserver(()=>{const next=read();if(next!==previous){previous=next;sync();}}).observe(status,{childList:true,characterData:true,subtree:true});
previous=read();sync();
})();
'''
    script=script.replace("STATUS_ID",json.dumps(status_id)).replace("STOP_ID",json.dumps(stop_id))
    if source.lower().count("</head>")!=1 or source.lower().count("</body>")!=1:raise RuntimeError("Stop gate HTML boundary drift")
    source=replace_once(source,"</head>",style+"\n</head>")
    return replace_once(source,"</body>","<script>\n"+script+"</script>\n</body>")

def check_stop_status_gate():
    fixture='<html><head></head><body><span id="companionStateLabel">IDLE</span><button id="stopButton">Stop</button></body></html>'
    patched=patch_stop_status_gate(fixture)
    assert patch_stop_status_gate(patched)==patched
    script=patched.split("<script>\n",1)[1].split("</script>",1)[0]
    js=r'''
const assert=require("node:assert/strict");
let now=0, label={textContent:"IDLE"}, stopButton={dataset:{}}, timer=null;
const performance={now:()=>now},document={getElementById:id=>id==="companionStateLabel"?label:stopButton};
const setTimeout=(fn,ms)=>(timer={fn,ms});
const clearTimeout=()=>{timer=null;};
class MutationObserver{constructor(fn){this.fn=fn;}observe(){globalThis.changed=this.fn;}}
''' + script + r'''
const blocked=()=>stopButton.dataset.swrlzStopBlocked==="true";
assert.equal(blocked(),true);
label.textContent="WORKING";globalThis.changed();assert.equal(blocked(),true);
now=3000;timer.fn();assert.equal(blocked(),false);
label.textContent="IDLE";globalThis.changed();assert.equal(blocked(),true);
label.textContent="QUEUED";globalThis.changed();now=4000;
label.textContent="IDLE";globalThis.changed();assert.equal(blocked(),true);
label.textContent="RUNNING";globalThis.changed();now=7000;timer.fn();assert.equal(blocked(),false);
label.textContent="IDLE";globalThis.changed();assert.equal(blocked(),true);
'''
    subprocess.run(["node","-e",js],check=True,timeout=15)

def _native_review_template(installed,canonical):
    """Match the existing resident lifecycle without installing or removing tuning."""
    import hashlib
    first='def read_resident_profile('
    launch='def _launch_vision(port,*,compact_review):'
    hook='    if not compact_review and port==PORT:cmd=resident_tuning(cmd)\n'
    if first not in canonical:return canonical
    a=canonical.index(first)
    b=canonical.index(launch,a)
    # Resident settings are independently managed. The release before tuning
    # has neither the intervening functions nor the resident-only invocation.
    if 'resident_tuning' not in installed and first not in installed:
        return replace_once(canonical[:a]+canonical[b:],hook,'')
    if installed.count(hook)!=1 or installed.count('def resident_tuning(cmd):')!=1:
        raise RuntimeError("Installed Vision resident profile drift")
    if canonical[a:b] in installed:return canonical
    # Accept only the two earlier shipped resident helper blocks. Retain the
    # exact installed bytes while checking the adjacent native loader.
    start=installed.index('def resident_tuning(cmd):')
    end=installed.find(launch,start)
    helpers=installed[start:end]
    if end<0 or first in installed or hashlib.sha256(helpers.encode()).hexdigest() not in {
            "bb5dbd28325163dec43a6738254ca711080ef75e7b950d1242abea311588dfe2",
            "2cf5d819c182c979d4df47746447ed91404b64973ae08aaec63bbd3bafadf5e8"}:
        raise RuntimeError("Installed Vision resident profile drift")
    return canonical[:a]+helpers+canonical[b:]


def patch_vision_capacity_gate(installed,canonical):
    """Keep the full loader at 7 GiB and install the native-only compact profile."""
    canonical=_native_review_template(installed,canonical)
    template="if RESIDENT is None and resident_pid() is None and available()>=int({}*GIB) and ready():"
    new=template.format("7.125")
    predecessors=[template.format(value) for value in ("7.5","7.25")]
    if canonical.count(new)!=1 or any(old in canonical for old in predecessors):
        raise RuntimeError("Canonical Vision capacity gate drift")
    result=installed
    if installed.count(new)!=1 or any(old in installed for old in predecessors):
        matches=[old for old in predecessors if installed.count(old)==1]
        if len(matches)!=1 or new in installed or sum(installed.count(old) for old in predecessors)!=1:
            raise RuntimeError("Installed Vision capacity gate drift")
        result=installed.replace(matches[0],new)
    # Change only the cold loader signature, admission and buffer sizes.
    # Keep the host's authentication, cleanup, launch and health logic.
    start=canonical.index("# One sequential, two-capture")
    signature=canonical[start:canonical.index("    cmd=[",start)]
    sizing=canonical[canonical.index("    if compact_review:",start):canonical.index("    api_key(create=True)",start)]
    if signature not in result:
        legacy='def new_model(port):\n    if not ready() or available()<7*GIB:raise RuntimeError("VISION_CAPACITY_UNAVAILABLE")\n'
        previous=canonical[start:canonical.index('def new_model(port):',start)]+"""def new_model(port,*,compact_review=False):
    required=int(NATIVE_REVIEW_GIB*GIB) if compact_review else 7*GIB
    if not ready() or available()<required:raise RuntimeError("VISION_CAPACITY_UNAVAILABLE")
"""
        old_signature=signature.replace("NATIVE_REVIEW_GIB=5.5","NATIVE_REVIEW_GIB=6.25")
        previous=previous.replace("NATIVE_REVIEW_GIB=5.5","NATIVE_REVIEW_GIB=6.25")
        variants=[v for v in (previous,old_signature) if result.count(v)==1]
        if "NATIVE_REVIEW_GIB" not in result and result.count(legacy)==1:variants.append(legacy)
        if len(variants)!=1:raise RuntimeError("Installed Vision loader drift")
        result=result.replace(variants[0],signature)
    earlier=sizing.replace('("--ctx-size","3072")','("--ctx-size","4096")')
    if result.count(earlier)==1:result=result.replace(earlier,sizing)
    prior_sizing=earlier.replace('("--batch-size","64"),("--ubatch-size","32")','("--batch-size","128"),("--ubatch-size","64")')
    if result.count(prior_sizing)==1:
        result=result.replace(prior_sizing,sizing)
    if sizing not in result:
        if "if compact_review:" in result:raise RuntimeError("Unexpected Vision buffer settings")
        anchor="    api_key(create=True)\n    helptext="
        if result.count(anchor)!=1:raise RuntimeError("Installed Vision sizing drift")
        result=result.replace(anchor,sizing+anchor)
    anchor='    if "--api-key-file" not in helptext'
    flags=canonical[canonical.index("    # Native review is single-use."):canonical.index(anchor,start)]
    if flags not in result:
        if result.count(anchor)!=1:raise RuntimeError("Installed Vision capability check drift")
        result=result.replace(anchor,flags+anchor)
    # Install both bounded-review fragments together, or reject a partial
    # or drifted host. Leave auth, health, lease and shutdown logic in place.
    paged=canonical[canonical.index("# Native-only paged review."):start]
    spawn=canonical[canonical.index("    # Limit only single-use paged"):canonical.index("    try:\n        deadline=",start)]
    if paged not in result and "# Native-only paged review." in result:
        import hashlib
        a=result.index("# Native-only paged review.")
        b=result.index("# One sequential, two-capture",a)
        if hashlib.sha256(result[a:b].encode()).hexdigest() not in {
                "17c26b0646636b17d21671b99f510985076849aa7f6c6330e2d03cc1284b6aff",
                "c3a2b901347c2e013c64c897a3c0c820e0e77270a443e848d244e2ddb36d2e43",
                "8ea157e2318541edb9e736e9dcb317985d99960bb820b6bfbb10fa1a69fb6102",
                "1c3c70cbcf527859840f47ed177aabd167db4200b3c72f170d08a3ba754e2fa8",
                "6e7fe1aa83f318898b8a5a07b2ae08ce355e1aef8f98c710a6c97f4645600707"}:
            raise RuntimeError("Installed paged review profile drift")
        result=result[:a]+paged+result[b:]
    if paged not in result or spawn not in result:
        old="\n    p=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n"
        if ("PAGED_REVIEW_GIB" in result or "_paged_command" in result
                or result.count(signature)!=1 or result.count(old)!=1):
            raise RuntimeError("Installed bounded Vision loader drift")
        result=result.replace(signature,paged+signature).replace(old,"\n"+spawn)
    compile(result,"swrlz_vision_runtime.py","exec")
    return result


def patch_wheel_account(source):
    marker="SWRLZ_WHEEL_ACCOUNT_CARD_V1"
    if marker in source:return source
    from html.parser import HTMLParser
    class Locate(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.card=None;self.depth=0;self.end=None;self.panes=[]
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if tag=="section" and attrs.get("data-settings-pane")=="you":self.panes.append(self.getpos())
            if tag=="div" and attrs.get("id")=="accountCard":
                if self.card is not None:raise ValueError("Duplicate account card")
                self.card=self.getpos();self.depth=1
            elif tag=="div" and self.depth:self.depth+=1
        def handle_endtag(self,tag):
            if tag=="div" and self.depth:
                self.depth-=1
                if self.depth==0:self.end=self.getpos()
    p=Locate();p.feed(source)
    if not p.card or not p.end or len(p.panes)!=1:raise RuntimeError("Live account card or You pane drift")
    offsets=[0]
    for line in source.splitlines(keepends=True):offsets.append(offsets[-1]+len(line))
    pos=lambda x:offsets[x[0]-1]+x[1]
    lo=pos(p.card);hi=source.index(">",pos(p.end))+1
    pane=source.index(">",pos(p.panes[0]))+1
    card=source[lo:hi]
    for id in ("accountName","accountMeta","accountAvatar","accountAction","googleSlot"):
        if card.count('id="'+id+'"')!=1:raise RuntimeError("Account card control missing: "+id)
    if pane>=lo:raise RuntimeError("Unexpected account panel ordering")
    return source[:pane]+"\n<!-- "+marker+" -->\n"+card+"\n"+source[pane:lo]+source[hi:]

def probe_paged_start():
    """Cold startup only in an isolated interpreter, no prompts or model inputs."""
    import json, re, socket, subprocess, sys, threading, time
    from pathlib import Path
    import swrlz_vision_runtime as rt
    if not int(rt.PAGED_REVIEW_GIB*rt.GIB)<=rt.available()<int(rt.NATIVE_REVIEW_GIB*rt.GIB):return
    cpu=rt.cpu_take("native-start-check")
    if cpu is None:return
    fd=None
    child=None
    readers=[]
    stats={"case":"paged-start","minFreeMiB":round(rt.available()/2**20)}
    def monitor(p):
        while p.poll() is None:
            try:
                for line in Path(f"/proc/{p.pid}/status").read_text().splitlines():
                    name=line.split(":")[0]
                    if name in ("VmData","RssAnon","RssFile","VmSwap"):
                        stats[name+"MiB"]=max(stats.get(name+"MiB",0),round(int(line.split()[1])/1024))
            except (OSError,IndexError,ValueError):pass
            stats["minFreeMiB"]=min(stats["minFreeMiB"],round(rt.available()/2**20))
            time.sleep(.1)
        stats["exit"]=p.returncode
    def classify(pipe):
        # Output only static categories. No raw process output leaves this pipe.
        with pipe:
            for line in pipe:
                for category,pattern in (("allocation",b"bad_alloc|cannot allocate|out of memory|failed to alloc|malloc failed"),
                        ("threads",b"resource temporarily unavailable|failed to create thread"),("arguments",b"invalid argument|unknown argument"),
                        ("mapping",b"mmap failed|failed to mmap"),("assert",b"assert|aborted"),("projector",b"mmproj|clip_model"),
                        ("weights",b"model_loader|load_tensors"),("context",b"llama_context|kv_cache"),("ready",b"server is listening")):
                    if re.search(pattern,line.lower()):stats[category]=True
    class LaunchObserver:
        def __getattr__(self,key):return getattr(subprocess,key)
        def Popen(self,cmd,**kwargs):
            if cmd[0]!="/usr/bin/prlimit":raise RuntimeError("Unexpected paged command")
            stats["limitMiB"]=int(cmd[1].split("=")[1])//2**20
            stats["ctx"]=int(cmd[cmd.index("--ctx-size")+1])
            kwargs["stderr"]=subprocess.PIPE
            p=subprocess.Popen(cmd,**kwargs)
            for fn,arg in ((monitor,p),(classify,p.stderr)):
                readers.append(threading.Thread(target=fn,args=(arg,),daemon=True))
                readers[-1].start()
            return p
    try:
        fd=rt.lease()
        if fd is None or rt.READY_FILE.exists() or rt.BAD_FILE.exists():return
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        rt.subprocess=LaunchObserver()
        # In this isolated process exercise the bounded cache even with spare
        # RAM. Keep real host accounting and the same safety guards.
        command=rt._paged_command
        rt._paged_command=lambda *args:command(*args,small_only=True)
        child=rt.new_paged_review(port,references=True)
        stats["fileBacked"]=True
        if rt.available()<int(3.5*rt.GIB):raise RuntimeError("Vision startup reserve unavailable")
    finally:
        try:rt.stop(child)
        finally:
            rt.release(fd)
            rt.cpu_release(cpu)
            for t in readers:t.join(timeout=2)
            print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(stats),file=sys.stderr,flush=True)


def probe_native_reference():
    """Run the installed image route on synthetic views only. No account, auth or HTTP ingress."""
    import json,re,sys,uuid
    import swrlz_vision_runtime as rt
    from native_job_controls_v1 import set_control
    from native_authoring_job_v1 import reference_or_vision_events
    from swrlz_native_job import PACKET_START,PACKET_END,packet_from_output
    from native_revision_v1 import source_document
    rid,tid=str(uuid.uuid4()),str(uuid.uuid4())
    images=[{"name":label,"data":"data:image/jpeg;base64,"+data}
            for label,data in zip(("Material sheet","Geometry sheet"),json.load(sys.stdin))]
    if len(images)!=2:raise RuntimeError("Missing synthetic paired views")
    set_control(rid,tid,"stop_next")
    task="@render Reconstruct the main female duelist character in these two views of the same subject. Use the color sheet for materials and the wireframe for proportions. Keep her unmasked and unarmed."
    stream=reference_or_vision_events({"prompt":task,"visionImages":images,"requestId":rid,"threadId":tid},None)
    output=[];phases=[];codes=[];pixel_samples=False;tones=False
    start_mib=round(rt.available()/2**20)
    reported=set()
    for row in stream:
        if row.get("phase")=="NATIVE_MODEL_REFERENCE_SOURCES":
            pixel_samples |= "from color pixels." in row.get("reason","")
            tones |= "Measured darker and lighter" in row.get("reason","")
        if row.get("phase") in ("NATIVE_MODEL_REFERENCE_SOURCES","NATIVE_MODEL_DESIGN_OK","NATIVE_MODEL_MATERIALS","NATIVE_MODEL_VISION_REVIEW","NATIVE_MODEL_READY") and row["phase"] not in reported:
            reported.add(row["phase"])
            print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"pair-progress","step":row["phase"],"freeMiB":round(rt.available()/2**20)}),file=sys.stderr,flush=True)
        if row["type"]=="DELTA":output.append(row["text"])
        if row["type"]=="STATUS":
            phases.append(row["phase"])
            code=re.fullmatch(r"(?:Reference reconstruction halted|Native modeling program rejected): ([A-Z_]{1,80})",row.get("reason",""))
            if code:codes.append(code[1])
            if row["phase"]=="NATIVE_MODEL_RENDER_REJECTED":
                problem=re.match(r"^((?:NATIVE_RENDER_|CAPTURE_)[A-Z_]{1,50}) stage=([a-z-]{1,32})\b",row.get("reason",""))
                if problem:codes.append(problem[1]+"@"+problem[2])
    text="".join(output)
    if PACKET_START not in text or "NATIVE_MODEL_STOPPED" not in phases:
        # Static phase IDs only, no Vision response, source pixels or prompts.
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"paired-reference-failure","phases":phases[-10:],"codes":codes[-2:],"startMiB":start_mib,"endMiB":round(rt.available()/2**20)}),file=sys.stderr,flush=True)
        raise RuntimeError("Paired reference job did not retain a verified checkpoint")
    packet=packet_from_output(text.rsplit(PACKET_START,1)[1].split(PACKET_END,1)[0].encode())
    review=packet.get("qualityReview",{})
    items={p["id"]:p for p in source_document(packet)["parts"]}
    if not {"face","arm-left","torso-cuirass"}<=items.keys() or not items["face"].get("uvPaintPNG"):
        raise RuntimeError("Missing reference character surfaces")
    verdict=review.get("verdict")
    count=review.get("referenceViewCount",0)
    print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"paired-reference","views":count,
        "parts":len(items),"painted":packet["textureReceipt"]["parts"],"verdict":verdict,
        "sampled":pixel_samples,"tones":tones,
        "style":"NATIVE_MODEL_REFERENCE_STYLE" in phases,"fitted":"NATIVE_MODEL_MEASURED" in phases,
        "reviewStatus":review.get("reason") if verdict=="unavailable" else "completed"}),file=sys.stderr,flush=True)
    if verdict not in ("acceptable","revise") or count<2 or len(review.get("referenceSha256",[]))!=count:
        raise RuntimeError("Paired-reference pixel review missing")
    print("SWRLZ_NATIVE_PAIRED_REFERENCE_LIVE_OK",file=sys.stderr,flush=True)
    print("SWRLZ_NATIVE_PAIRED_REFERENCE_QA_JPEG "+packet["previewJpeg"],file=sys.stderr,flush=True)


def deploy_native_worker(rev):
    """Install a bounded, native-only production worker and verify end-to-end delivery."""
    import sys,runpy,http.cookiejar,uuid,urllib.parse,base64
    helper_dir=SOURCE/"training/forge-modeling"
    sys.path.insert(0,str(helper_dir))
    # Use a fixed, receipt-checked copy of the native §E editor in the
    # private worker. Never write into the public engine or an active scene.
    import swrlz_native_worker as capture_worker
    capture_pack=capture_worker.build_capture_pack(SOURCE/".deploy/engine-runtime/payload")
    origin,manifest,asset=capture_worker.capture_assets(capture_pack)
    capture_worker.capture_module(asset(capture_worker.RUNTIME))
    print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(dict(case="capture-engine",origin=origin,
        sha256=manifest["assets"][capture_worker.RUNTIME]["sha256"])),flush=True)
    del asset
    route_helpers=runpy.run_path(str(helper_dir/"swrlz_native_route.py"))
    revision_helpers=runpy.run_path(str(helper_dir/"native_revision_v1.py"))
    author_helpers=runpy.run_path(str(helper_dir/"native_authoring_job_v1.py"))
    control_helpers=runpy.run_path(str(helper_dir/"native_job_controls_v1.py"))
    control_helpers["selftest"]()
    import native_authoring_v1,native_authoring_job_v1,native_revision_v1,native_model_library_v1
    native_model_library_v1.selftest()
    from native_guest_chat_v1 import patch_station as patch_guest_station
    subprocess.run([PYTHON,str(helper_dir/"native_authoring_v1.py")],cwd=helper_dir,check=True,timeout=120)
    # The HD character fixture creates large temporary meshes. Release
    # its entire allocator before restarting chat and admitting Vision.
    subprocess.run([PYTHON,str(helper_dir/"native_authoring_job_v1.py")],cwd=helper_dir,check=True,timeout=120)
    native_revision_v1.selftest()
    subprocess.run([PYTHON,str(helper_dir/"native_guest_chat_v1.py")],check=True,timeout=20)
    # JavaScript fixture runs on the GitHub runner (Node is not installed on OVH).
    job=runpy.run_path(str(helper_dir/"swrlz_native_job.py"))
    geometry=runpy.run_path(str(helper_dir/"swrlz_native_geometry.py"))
    for family in ("cube","sword"):
        doc,stats,raw=geometry["build"](family)
        print("SWRLZ_NATIVE_GEOMETRY_READY "+json.dumps({"family":family,**stats}),flush=True)
    ui=PREVIEW/"chat/§wyrlz/index.html"
    router=PREVIEW/"model_router.py"
    updates={}
    for name in ("swrlz_native_route.py","swrlz_native_job.py","swrlz_native_geometry.py","swrlz_native_worker.py","native_revision_v1.py","native_authoring_v1.py","native_character_v1.py","native_detail_v1.py","native_limb_v1.py","native_animal_v1.py","native_animal_edit_v1.py","native_coat_v1.py","native_landmarks_v1.py","native_reference_v1.py","native_authoring_job_v1.py","native_model_library_v1.py","native_job_controls_v1.py","native_guest_chat_v1.py","native_three_vendor.mjs","native_three_vendor.json"):
        updates[PREVIEW/name]=(helper_dir/name).read_bytes()
    updates[PREVIEW/capture_worker.PACK_NAME]=capture_pack
    router_before=router.read_text()
    if "SWRLZ_NATIVE_ROUTE_V3_ROUTER" not in router_before:
        raise RuntimeError("Live native route missing")
    updates[router]=author_helpers["patch_router"](revision_helpers["patch_router"](route_helpers["patch_router_history"](router_before))).encode()
    station=PREVIEW/"station.py"
    station_before=station.read_text()
    guest_durability_new="SWRLZ_GUEST_CHAT_DURABILITY_V1" not in station_before
    updates[station]=author_helpers["patch_reference_station"](patch_guest_station(control_helpers["patch_station"](revision_helpers["patch_station"](station_before)))).encode()
    # Patch the already-installed Vision module in place with exact drift
    # checks. Never replace its other routing/auth/lease logic.
    vision_runtime=PREVIEW/"swrlz_vision_runtime.py"
    updates[vision_runtime]=patch_vision_capacity_gate(
        vision_runtime.read_text(),
        (SOURCE/"scripts/ovh_vision_runtime.py").read_text()).encode()
    before=ui.read_text()
    script=(helper_dir/"native_packet_ui_v1.js").read_text()
    if "</script" in script.lower() or "SWRLZ_NATIVE_PACKET_UI_V1" not in script:
        raise RuntimeError("Invalid packet UI source")
    if "SWRLZ_NATIVE_PACKET_UI_V1" not in before:
        position=before.lower().rfind("</body>")
        if position<0:raise RuntimeError("Chat UI closing body missing")
        before=before[:position]+"\n<script>\n"+script+"\n</script>\n"+before[position:]
    else:
        # Replace the existing independent packet script instead of leaving stale UI.
        marker=before.index("/* SWRLZ_NATIVE_PACKET_UI_V1")
        start=before.rfind("<script>",0,marker)
        end=before.index("</script>",marker)+len("</script>")
        if start<0 or before[start+len("<script>"):marker].strip():
            raise RuntimeError("Native packet UI script boundary drift")
        before=before[:start]+"<script>\n"+script+"\n</script>"+before[end:]
    before=patch_wheel_account(patch_stop_status_gate(patch_conversation_refresh(patch_composer_double_enter(before))))
    import native_upload
    updates[station]=native_upload.station(updates[station].decode()).encode()
    before=native_upload.ui(before,helper_dir)
    updates[ui]=before.encode()
    originals={p:p.read_bytes() if p.exists() else None for p in updates}
    for p,data in updates.items():
        if p.is_symlink():raise RuntimeError("Unexpected native worker symlink")
        if p.suffix==".py":compile(data,str(p),"exec")
    # Reference changes require a real Vision comparison after capture.
    # When it cannot even start, preserve the deployed UI and all active jobs.
    if any(updates[p]!=originals[p] for p in (PREVIEW/"native_reference_v1.py",vision_runtime)):
        import inspect
        from native_vision_preflight import wait_for_reference_capacity,swap_snapshot
        candidate=runpy.run_path(str(SOURCE/"scripts/ovh_vision_runtime.py"))
        minimum=int(candidate["PAGED_REVIEW_GIB"]*candidate["GIB"])
        capacity_script=inspect.getsource(swap_snapshot)+"\n"+inspect.getsource(wait_for_reference_capacity)+"""
import json,sys,time
import swrlz_vision_runtime as rt
result=wait_for_reference_capacity(lambda:(rt.available(),rt.resident_pid() is not None),
                                   int(sys.argv[1]),sleep=time.sleep)
with open("/proc/meminfo") as mem:
    result.update(swap_snapshot(mem))
print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(result),file=sys.stderr,flush=True)
if not result["admitted"]:
    sys.exit("Insufficient memory for reference review. No preview files changed. Retry when capacity is available.")
"""
        subprocess.run([PYTHON,"-B","-c",capacity_script,str(minimum)],cwd=PREVIEW,check=True,timeout=65)
    changed=[]
    try:
        for p,data in updates.items():
            if data==originals[p]:continue
            if originals[p] is None:
                with p.open("xb") as out:out.write(data)
                os.chmod(p,0o644)
            else:
                backup=p.with_name(p.name+".ovh-"+rev[:12]+".bak")
                if not backup.exists():
                    with backup.open("xb") as out:out.write(originals[p])
                write_atomic(p,data)
            changed.append(p)
        subprocess.run([PYTHON,"-c","from ovh_chat import app"],cwd=PREVIEW,check=True,timeout=45)
        restart()
        # A warm resident is preferred, not the only supported admission.
        # This subprocess never loads models or changes service/lease state.
        # The real native review below proves the actual warm or cold path.
        import inspect
        from native_vision_preflight import vision_preflight_mode,check_vision_preflight
        check_vision_preflight()
        readiness_script=inspect.getsource(vision_preflight_mode)+"\n"+"""import json, re, time
import swrlz_vision_runtime as rt
import subprocess
helptext=subprocess.check_output([str(rt.BIN),"--help"],stderr=subprocess.STDOUT,text=True,timeout=15)
caps=set(re.findall(r"--[a-z0-9-]+",helptext))
print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"native-vision-options","features":sorted(caps.intersection(
    {"--mmap","--no-mmap","--no-repack","--no-warmup","--cache-type-k","--cache-type-v","--flash-attn","--image-max-tokens"}))}),file=__import__('sys').stderr,flush=True)
deadline=time.monotonic()+120
cold_samples=0
while True:
    available_bytes=rt.available()
    info={"availableGiB":round(available_bytes/rt.GIB,3),"weightsReady":rt.ready(),"residentReady":rt.resident_pid() is not None,"unhealthy":rt.BAD_FILE.exists(),"readyMarker":rt.READY_FILE.exists()}
    try:
        diagnostic=json.loads(rt.DIAG_FILE.read_text())
        for k in ("stage","error"):
            value=diagnostic.get(k)
            if isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9_]{1,80}",value):info[k]=value
    except (OSError,ValueError):pass
    # Bounded host accounting only; no process arguments, paths, or prompts.
    try:
        with open("/proc/meminfo") as mem:
            allowed={"MemTotal","MemAvailable","AnonPages","Cached","SReclaimable","SwapTotal","SwapFree"}
            info["memoryMiB"]={row.split(":")[0]:round(int(row.split()[1])/1024,1)
                for row in mem if row.split(":")[0] in allowed}
    except (OSError,ValueError,IndexError):pass
    mode=vision_preflight_mode(info,available_bytes,rt.GIB)
    cold_samples=cold_samples+1 if mode in ("cold-eligible","compact-eligible","deferred-capacity") else 0
    if mode=="warm" or cold_samples>=3:
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"vision-preflight",**info,"admission":mode}),flush=True)
        break
    if time.monotonic()>=deadline:
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"vision-preflight",**info,"admission":"blocked"}),flush=True)
        raise RuntimeError("Neither warm nor cold Vision admission ready after restart")
    time.sleep(2)
"""
        subprocess.run([PYTHON,"-c",readiness_script],cwd=PREVIEW,check=True,timeout=140)
        subprocess.run([PYTHON,"-c",inspect.getsource(probe_paged_start)+"\nprobe_paged_start()"],cwd=PREVIEW,check=True,timeout=100)
        base="http://127.0.0.1:8766"
        subprocess.run(["/srv/swrlz/browser-venv/bin/python",str(helper_dir/"native_upload_qa.py")],cwd=PREVIEW,check=True,timeout=85)
        subprocess.run(["/srv/swrlz/browser-venv/bin/python","-c","from swrlz_native_worker import check_vendor_browser;check_vendor_browser()"],cwd=PREVIEW,check=True,timeout=60)
        # Recheck the installed private editor before model inference.
        subprocess.run(["/srv/swrlz/browser-venv/bin/python","-c",
            "from swrlz_native_worker import RUNTIME,capture_assets,capture_module; kind,_,read=capture_assets(); assert kind=='sealed-worker'; capture_module(read(RUNTIME))"],
            cwd=PREVIEW,check=True,timeout=15)
        # Verify the newly served UI before expensive model inference. The
        # independent Chromium fixture uses only synthetic status/button nodes.
        with urllib.request.urlopen(base+"/chat/%C2%A7wyrlz/",timeout=10) as r:
            served=r.read(8*1024*1024)
            if b"SWRLZ_STOP_STATUS_GATE_V2" not in served:raise RuntimeError("Stop gate not served")
            if b"SWRLZ_WHEEL_ACCOUNT_CARD_V1" not in served:raise RuntimeError("Account card migration not served")
            print("SWRLZ_WHEEL_ACCOUNT_CARD_LIVE_OK",flush=True)
        stop_browser_qa="""import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from native_packet_ui_qa import check_stop_gate
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,
        proxy={'server':'http://127.0.0.1:9','bypass':''},args=['--proxy-bypass-list=<-loopback>','--disable-dev-shm-usage','--disable-background-networking'],timeout=20000)
    ctx=b.new_context(viewport={'width':412,'height':915},service_workers='block')
    try:
        ctx.route('**/*',lambda r:r.abort())
        check_stop_gate(ctx,Path(sys.argv[1]).read_text())
    finally:ctx.close();b.close()
"""
        subprocess.run(["/srv/swrlz/browser-venv/bin/python","-c",stop_browser_qa,str(ui)],
            cwd=helper_dir,check=True,timeout=45)
        review_modes={}
        def native_probe(label,prompt,family,session=None,parent=None,checkpoint_action=None,retry_unstarted=True):
            opener,tid=session if session is not None else (urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())),"ovh-native-worker-"+str(uuid.uuid4()))
            rid=str(uuid.uuid4())
            payload={"modelId":"700m","prompt":prompt,"threadId":tid,"requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
            start=time.monotonic()
            req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
            with opener.open(req,timeout=15) as r:
                if r.status!=202:raise RuntimeError("Native job not admitted")
                r.read()
            if checkpoint_action is not None:
                if checkpoint_action not in ("pause_next","stop_next"):
                    raise ValueError("INVALID_PROBE_CHECKPOINT_ACTION")
                # Exercise the authenticated, same-origin control endpoint, not
                # an in-memory shortcut. This probe owns an isolated test thread.
                body={"requestId":rid,"threadId":tid,"mode":checkpoint_action}
                control_req=urllib.request.Request(
                    base+"/api/lalm_station/native-model-control",
                    data=json.dumps(body).encode(),
                    headers={"Content-Type":"application/json","Origin":base},method="POST")
                with opener.open(control_req,timeout=15) as response:
                    control=json.load(response)
                if not control.get("ok") or control.get("mode")!=checkpoint_action:
                    raise RuntimeError("Checkpoint control not accepted")
                print("SWRLZ_NATIVE_CHECKPOINT_CONTROL_ACCEPTED "+
                      json.dumps({"case":label,"mode":checkpoint_action}),flush=True)
            phases=[];parts=[];first=None;terminal=None
            try:
                # Model inference may be silent during constrained decoding.
                # Socket idleness is NOT the 420s absolute native job limit.
                with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=120) as r:
                    for raw in r:
                        if time.monotonic()-start>420:raise RuntimeError("Native job deadline")
                        try:e=json.loads(raw)
                        except ValueError:continue
                        if e.get("type")=="STATUS":phases.append((e.get("phase"),str(e.get("reason",""))[:300]))
                        if e.get("type")=="DELTA":
                            piece=str(e.get("text") or "")
                            if piece and first is None:first=round(time.monotonic()-start,3)
                            parts.append(piece)
                        if e.get("type") in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):
                            terminal=e["type"];break
            except Exception as exc:
                print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":label,"error":type(exc).__name__,"phases":([p for p in phases if p[0].startswith("NATIVE_MODEL_") and p[0]!="NATIVE_MODEL_DECODING"][-32:]+[p for p in phases if p[0]=="NATIVE_MODEL_DECODING"][-3:]),"durationSec":round(time.monotonic()-start,2),"firstTextSec":first}),file=sys.stderr,flush=True)
                raise
            answer="".join(parts)
            flags=[x[0] for x in phases]
            if prompt.lstrip().lower().startswith("@render ") and "NATIVE_MODEL_EXPLICIT_RENDER" not in flags:
                raise RuntimeError("Explicit render dispatch not observed: "+label)
            print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":label,"firstTextSec":first,"durationSec":round(time.monotonic()-start,2),"terminal":terminal,"phases":([p for p in phases if p[0].startswith("NATIVE_MODEL_") and p[0]!="NATIVE_MODEL_DECODING"][-32:]+[p for p in phases if p[0]=="NATIVE_MODEL_DECODING"][-3:]),"textChars":len(answer)}),file=sys.stderr,flush=True)
            # Only retry terminal failures that emitted no activity. Never
            # repeat a revision, cancellation, or an in-progress request.
            if retry_unstarted and parent is None and terminal=="FAILED" and not phases and not answer and time.monotonic()-start>=230:
                print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":label,"retry":"no-generation-started"}),file=sys.stderr,flush=True)
                return native_probe(label,prompt,family,session=session,checkpoint_action=checkpoint_action,retry_unstarted=False)
            if terminal not in ("COMPLETE","COMPLETED") or first is None or first>5 or "NATIVE_MODEL_READY" not in flags:
                raise RuntimeError("Native production did not complete: "+label)
            if any(x in flags for x in ("GITHUB_STAGE_LOCKED","CREATIVE_MUSIC_STARTED","CODER_AUTO_ROUTE","NATIVE_MODEL_FAILED")):
                raise RuntimeError("Unwanted route or production failure: "+label)
            opening=job["PACKET_START"];closing=job["PACKET_END"]
            if opening not in answer:raise RuntimeError("Native packet missing in stream")
            visible=answer.split(opening,1)[0]
            for step in ("Modeling activity","Wireframe captured","Upload procedural textures","Render finished material views"):
                if step not in visible:raise RuntimeError("Visible native activity missing: "+step)
            for phase in ("NATIVE_MODEL_WIREFRAME_READY","NATIVE_MODEL_TEXTURE_UPLOAD","NATIVE_MODEL_MATERIAL_VIEWS"):
                if phase not in flags:raise RuntimeError("Native renderer phase missing: "+phase)
            if not flags.index("NATIVE_MODEL_WIREFRAME_READY")<flags.index("NATIVE_MODEL_TEXTURE_UPLOAD")<flags.index("NATIVE_MODEL_MATERIAL_VIEWS")<flags.index("NATIVE_MODEL_READY"):raise RuntimeError("Native stage order invalid")
            raw_packet=answer.rsplit(opening,1)[1].split(closing,1)[0]
            packet=job["packet_from_output"](raw_packet.encode())
            if packet["family"]!=family:raise RuntimeError("Wrong native geometry family")
            if family=="authored" and packet.get("qualityReview",{}).get("verdict")=="unavailable":
                # Operational evidence only: no images, prompts, user IDs,
                # process args or credentials. Distinguishes a dead resident
                # from a transient health error and a memory admission loss.
                import importlib.util
                _spec=importlib.util.spec_from_file_location(
                    "_swrlz_native_vision_diag",str(PREVIEW/"swrlz_vision_runtime.py"))
                if _spec is None or _spec.loader is None:
                    raise RuntimeError("VISION_DIAGNOSTIC_SOURCE_MISSING")
                _vision_diag=importlib.util.module_from_spec(_spec)
                _spec.loader.exec_module(_vision_diag)
                health={"case":"vision-review-unavailable","availableGiB":round(_vision_diag.available()/_vision_diag.GIB,3),
                        "residentReady":_vision_diag.resident_pid() is not None,
                        "weightsReady":_vision_diag.ready(),
                        "unhealthy":_vision_diag.BAD_FILE.exists(),
                        "reviewReason":str(packet["qualityReview"].get("reason",""))[:64]}
                try:
                    info=json.loads(_vision_diag.DIAG_FILE.read_text())
                    for key in ("stage","error"):
                        value=info.get(key)
                        if isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9_]{1,80}",value):
                            health[key]=value
                except (OSError,ValueError):pass
                print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(health),flush=True)
            if checkpoint_action is not None:
                if "NATIVE_MODEL_CHECKPOINT" not in flags:
                    raise RuntimeError("Native Vision checkpoint was not emitted")
                expected="NATIVE_MODEL_STOPPED" if checkpoint_action=="stop_next" else "NATIVE_MODEL_PAUSED"
                if expected not in flags:
                    raise RuntimeError("Native checkpoint control did not terminate the current job")
            if parent is None and family=="authored":
                quality=packet.get("qualityReview",{})
                if quality.get("verdict") not in ("acceptable","revise","unavailable"):raise RuntimeError("Missing quality review state")
                if quality["verdict"]!="unavailable" and ("NATIVE_MODEL_VISION_RESULT" not in flags or not re.fullmatch(r"[a-f0-9]{64}",quality.get("reviewedWireframeSha256",""))):raise RuntimeError("Missing actual visual review receipt")
                if quality["verdict"]!="unavailable" and quality["reviewedWireframeSha256"]==packet.get("wireframeSha256"):
                    # Public synthetic test labels only. Never log images or feedback here.
                    modes=[reason for phase,reason in phases if phase=="NATIVE_MODEL_VISION_ADMISSION"]
                    review_modes[label]=("paged" if any(x.startswith("Loading paged Vision") for x in modes)
                                         else "compact" if any(x.startswith("Loading compact Vision") for x in modes)
                                         else "full" if any(x.startswith("Loading Vision") for x in modes) else "resident")
            if not packet.get("wireframeJpeg") or packet.get("wireframeSha256")==packet.get("previewSha256"):raise RuntimeError("Missing distinct native geometry capture")
            if packet.get("textureReceipt",{}).get("parts",0)<1:raise RuntimeError("Native material stage has no UV-painted component")
            if parent is not None:
                lineage=packet.get("lineage",{})
                if lineage.get("parentSha256")!=parent["geometry"]["sha256"] or lineage.get("revision")!=parent.get("lineage",{}).get("revision",1)+1 or "NATIVE_MODEL_REVISION" not in flags:
                    raise RuntimeError("Native revision lineage failed")
                print("SWRLZ_NATIVE_WORKER_REVISION_OK "+json.dumps(lineage),flush=True)
            # Check the same data survives the existing session/thread projection.
            found=False
            for attempt in range(12):
                with opener.open(base+"/api/lalm_station/sync",timeout=10) as r:
                    data=json.load(r)
                candidates=[]
                active=data.get("activeGeneration") or {}
                if active.get("requestId")==rid:candidates.append(str(active.get("text") or ""))
                threads=data.get("threads") or (data.get("state") or {}).get("threads") or []
                for thread in threads:
                    if thread.get("id")!=tid:continue
                    for msg in thread.get("messages",[]):
                        if msg.get("role")=="assistant" and (msg.get("meta") or {}).get("requestId")==rid:
                            candidates.append(str(msg.get("text") or msg.get("content") or ""))
                if any(raw_packet in x for x in candidates):
                    found=True
                    break
                time.sleep(.35)
            if not found:raise RuntimeError("Native packet missing from Station readback: "+label)
            receipt={k:packet[k] for k in ("name","family","geometry","renderer","build","viewReceipts","previewSha256","wireframeSha256","textureReceipt","visualReview","activeProjectApply")}
            print("SWRLZ_NATIVE_WORKER_RENDER_OK "+json.dumps(receipt,ensure_ascii=False),file=sys.stderr,flush=True)
            # Only synthetic test preview pixels are exposed in the deployment log.
            if family=="authored":
                print("SWRLZ_NATIVE_WORKER_QA_JPEG "+packet["previewJpeg"],file=sys.stderr,flush=True)
                print("SWRLZ_NATIVE_WORKER_WIREFRAME_JPEG "+packet["wireframeJpeg"],file=sys.stderr,flush=True)
            return packet
        def source(packet):
            import gzip
            return json.loads(gzip.decompress(base64.b64decode(packet["modelGzip"])))
        hero=native_probe("original-duelist","@render an original tall slender duelist character named Lyra with lilac hair in a high ponytail with violet tips, a bare midriff, violet eyes, purple armor and silver trim, unmasked, no cape, unarmed.","authored",checkpoint_action="stop_next")
        pieces={p["id"]:p for p in source(hero)["parts"]}
        if not {"torso-cuirass","face","neck-liner","hair-ponytail","panel-left"}<=pieces.keys() or {"mask-guard","grip","mantle-left"} & pieces.keys() or pieces["hair-ponytail"]["color"].upper()!="#AF9DCA":
            raise RuntimeError("Custom duelist specification mismatch")
        for ident in ("face","arm-left","abdomen","ear-right","hair-crown","hair-ponytail","eye-left","lips","brow-left"):
            if not pieces[ident].get("uvPaintPNG"):raise RuntimeError("Missing painted anatomy "+ident)
        if hero["geometry"]["triangles"]<65000 or pieces["hair-ponytail"]["uvPaintSourceH"]<384:
            raise RuntimeError("Default character detail regression")
        preview=base64.b64decode(hero["previewJpeg"])
        import struct
        marker=preview.find(b"\xff\xc0")
        if marker<0 or struct.unpack_from(">HH",preview,marker+5)!=(996,768):
            raise RuntimeError("Native portrait views missing")
        # Keep the compressed guest packet for browser QA. Its deserialized
        # float/index arrays are no longer needed while Vision runs.
        del pieces,preview
        native_authoring_job_v1.reclaim_native_review_heap()
        print("SWRLZ_NATIVE_CHARACTER_LIVE_OK",flush=True)
        # A change in image interpretation must also work through the installed
        # image worker. Reuse only the generated public guest test views.
        if PREVIEW/"native_reference_v1.py" in changed or vision_runtime in changed:
            subprocess.run([PYTHON,"-c",inspect.getsource(probe_native_reference)+"\nprobe_native_reference()"],
                cwd=PREVIEW,input=json.dumps([hero["previewJpeg"],hero["wireframeJpeg"]]).encode(),
                check=True,timeout=720)
        simple_session=(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())),"ovh-native-guest-durable-"+str(uuid.uuid4()))
        simple=native_probe("simple-lantern","@render a lantern.","authored",session=simple_session,checkpoint_action="stop_next")
        if simple.get("checkpoint",{}).get("number")!=1:
            raise RuntimeError("Native first checkpoint stop was not preserved")
        if simple["geometry"]["parts"]<2 or simple["geometry"]["triangles"]<60:raise RuntimeError("Simple lantern needs a multipart geometry")
        print("SWRLZ_NATIVE_SIMPLE_PROMPT_LIVE_OK",flush=True)
        print("SWRLZ_NATIVE_CHECKPOINT_CONTROL_LIVE_OK",flush=True)
        if any(PREVIEW/name in changed for name in (
                "native_animal_v1.py","native_animal_edit_v1.py","native_coat_v1.py",capture_worker.PACK_NAME)):
            animal_session=(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())),
                            "ovh-native-guest-durable-"+str(uuid.uuid4()))
            fox=native_probe("standing-fox","@render a fox","authored",session=animal_session,checkpoint_action="stop_next")
            if fox.get("rendererSource")!="sealed-worker" or fox.get("rendererSourceSha256")!=manifest["assets"][capture_worker.RUNTIME]["sha256"]:
                raise RuntimeError("Unexpected capture source")
            revised=native_probe("guided-fox","Give her a 25% bushier tail and ice blue eyes.",
                                 "authored",session=animal_session,parent=fox)
            before={p["id"]:p for p in source(fox)["parts"]}
            after={p["id"]:p for p in source(revised)["parts"]}
            if (before.keys()!=after.keys() or not before["body"]["group"].startswith("Fauna fox ")
                    or sorted(k for k in after if after[k]!=before[k])!=["iris-left","iris-right","tail"]
                    or after["tail"]["topologyMesh"]==before["tail"]["topologyMesh"]
                    or not all(after["iris-"+side]["color"]=="#98DBF6" for side in ("left","right"))):
                raise RuntimeError("Animal revision scope mismatch")
            print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(dict(case="guided-fox",verified=True,
                preserved=len(before)-3,edited=3,renderer=revised["rendererSource"])),file=sys.stderr,flush=True)
            del fox,revised,before,after
        session=(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())),"ovh-native-authoring-"+str(uuid.uuid4()))
        first=native_probe("ashfang-complex","Create an original native §E 3D model of a legendary dragon-themed battle axe named Ashfang. Give it curved obsidian axe heads, crimson metallic trim, a twisted handle, golden ornaments and a glowing emerald core. Construct custom geometry through programming inference. Render the actual model from four viewpoints and provide the editable native JSON.","authored",session=session,checkpoint_action="stop_next")
        if first.get("checkpoint",{}).get("number")!=1:
            raise RuntimeError("Complex native first checkpoint stop was not preserved")
        # This probe validates the initial complex asset and two explicit
        # revisions below. Autonomous refinement remains enabled in normal
        # requests and must not extend this synthetic acceptance sequence.
        print("SWRLZ_NATIVE_COMPLEX_CHECKPOINT_CONTROL_LIVE_OK",flush=True)
        # Cold eligibility is not a completed review. Require a real matching
        # receipt from one or both synthetic native assets, as before.
        if not any(x.get("qualityReview",{}).get("verdict") in ("acceptable","revise")
                   and x.get("qualityReview",{}).get("reviewedWireframeSha256")==x.get("wireframeSha256")
                   and bool(x.get("wireframeSha256")) for x in (simple,first)):
            raise RuntimeError("No real warm or sequential Vision review completed")
        print("SWRLZ_NATIVE_VISIBLE_ACTIVITY_LIVE_OK",flush=True)
        # Run unrelated text generation after the memory-sensitive native
        # review so its working set cannot consume cold Vision headroom.
        probe("code","Write a Python function double(x) that returns x multiplied by 2. Return only code.","code")
        probe("math","Hey §wyrlz, what is 2 + 2?","math")
        print("SWRLZ_NATIVE_VISUAL_REVIEW_LIVE_OK",flush=True)
        d=source(first)
        if "ashfang" not in d["name"].casefold() or len(d["parts"])<4 or first["geometry"]["triangles"]<=60:
            raise RuntimeError("Complex authored asset did not match acceptance")
        def green(p):
            rgb=p["color"]
            return int(rgb[3:5],16)>max(int(rgb[1:3],16),int(rgb[5:7],16))
        # Evaluate the actual requested cutting silhouette and glow, not just
        # the presence of a syntactically valid document or a green object.
        def bounds(part):
            xyz=part["topologyMesh"]["positions"]
            pos=part["position"]
            return [[min(xyz[k::3])+pos[k],max(xyz[k::3])+pos[k]] for k in range(3)]
        rows=[{"id":p["id"],"color":p["color"],"material":p["material"],"bounds":bounds(p)} for p in d["parts"]]
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps({"case":"ashfang-components","parts":rows},separators=(",",":")),file=sys.stderr,flush=True)
        target=next((p["id"] for p in d["parts"] if green(p) and p["material"]=="emissive"),None)
        if not target:raise RuntimeError("Ashfang has no glowing emerald-colored component")
        full_height=max(r["bounds"][1][1] for r in rows)-min(r["bounds"][1][0] for r in rows)
        def cutting_profile(row):
            x,y,z=(b[1]-b[0] for b in row["bounds"])
            return re.search(r"blade|head|axe",row["id"],re.I) and x>=full_height*.12 and y>=full_height*.12 and z<min(x,y)*.6
        if not any(cutting_profile(row) for row in rows):
            raise RuntimeError("Ashfang has no broad thin cutting profile")
        recolored=native_probe("revision-2","Make the part with id "+target+" red. Change only that part's color and preserve all other parts.","authored",session=session,parent=first)
        if recolored["lineage"]["changedPartIds"]!=[target] or recolored["lineage"]["preservedParts"]!=len(d["parts"])-1 or recolored["lineage"]["addedPartIds"] or recolored["lineage"]["removedPartIds"]:
            raise RuntimeError("Authored revision changed unexpected parts")
        before_parts={p["id"]:p for p in d["parts"]}
        after_parts={p["id"]:p for p in source(recolored)["parts"]}
        if any(before_parts[k]!=after_parts[k] for k in before_parts if k!=target) or {k:v for k,v in before_parts[target].items() if k!="color"}!={k:v for k,v in after_parts[target].items() if k!="color"}:
            raise RuntimeError("Authored revision did not preserve unchanged source")
        rgb=after_parts[target]["color"]
        if int(rgb[1:3],16)<=max(int(rgb[3:5],16),int(rgb[5:7],16)):
            raise RuntimeError("Target was not red")
        rerendered=native_probe("revision-3","@render Render it again.","authored",session=session,parent=recolored)
        if rerendered["geometry"]["sha256"]!=recolored["geometry"]["sha256"] or rerendered["lineage"]["changedPartIds"]:
            raise RuntimeError("Rerender changed model source")
        print("SWRLZ_NATIVE_AUTHORING_LIVE_OK",flush=True)
        print("SWRLZ_NATIVE_WIREFRAME_FINISH_LIVE_OK",flush=True)
        with urllib.request.urlopen(base+"/chat/%C2%A7wyrlz/",timeout=10) as r:
            served=r.read(8*1024*1024)
            if b"SWRLZ_NATIVE_PACKET_UI_V1" not in served or b"SWRLZ_DOUBLE_ENTER_V1" not in served:
                raise RuntimeError("Native packet UI or composer patch not served")
        subprocess.run(["/srv/swrlz/browser-venv/bin/python",str(helper_dir/"native_packet_ui_qa.py"),str(helper_dir/"native_packet_ui_v1.js"),str(ui)],
            input=json.dumps(hero,ensure_ascii=False).encode(),check=True,timeout=70)
        print("SWRLZ_NATIVE_EXPLICIT_RENDER_LIVE_OK",flush=True)
        if guest_durability_new:
            # Prove the exact native packet survived an actual service restart.
            # The synthetic guest jar is never an authenticated account.
            opener,tid=simple_session
            def guest_thread(opener):
                with opener.open(base+"/api/lalm_station/sync",timeout=10) as r:
                    snapshot=json.load(r)
                threads=snapshot.get("threads") or (snapshot.get("state") or {}).get("threads") or []
                return next((t for t in threads if t.get("id")==tid),None),snapshot.get("activeGeneration")
            before,_=guest_thread(opener)
            if not before or not any(simple["geometry"]["sha256"] in str(m.get("text") or m.get("content") or "") for m in before.get("messages",[])):raise RuntimeError("Native guest snapshot not committed")
            restart()
            after,active=guest_thread(opener)
            if before!=after or active is not None:raise RuntimeError("Guest checkpoint not restored across restart")
            stranger=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            if guest_thread(stranger)[0] is not None:raise RuntimeError("Guest checkpoint isolation failed")
            print("SWRLZ_GUEST_CHAT_RESTART_LIVE_OK",flush=True)
        # Keep the mobile generation separate from latency probes. A verified
        # browser card can appear before the worker releases its CPU lease.
        # An older deployment uses the same boundary marker. Probe the actual
        # mobile interface when the implementation within the boundary changes.
        if native_upload.FEED.encode() not in originals[ui] or PREVIEW/"native_reference_v1.py" in changed:
            subprocess.run(["/srv/swrlz/browser-venv/bin/python",str(helper_dir/"native_upload_qa.py"),
                            "--render-feed"],cwd=PREVIEW,check=True,timeout=550)
            print("SWRLZ_NATIVE_MOBILE_FEED_LIVE_OK",file=sys.stderr,flush=True)
        print("SWRLZ_NATIVE_WORKER_LIVE_OK",flush=True)
        print("SWRLZ_NATIVE_WORKER_LIVE_OK review_modes="+json.dumps(review_modes,sort_keys=True),flush=True)
    except Exception:
        for p in reversed(changed):
            if originals[p] is None:p.unlink(missing_ok=True)
            else:write_atomic(p,originals[p])
        if changed:restart()
        raise
    print(rev,flush=True)

def main():
    if os.geteuid() == 0:
        raise RuntimeError("Run as deployment user, not root")
    rev = subprocess.check_output(["git", "-C", str(SOURCE), "rev-parse", "HEAD"], text=True).strip()
    # Explicit inspection request commits use the existing unprivileged command
    # without changing services, files in PREVIEW, or dashboard hosting.
    changed_paths = subprocess.check_output(
        ["git", "-C", str(SOURCE), "diff-tree", "--no-commit-id", "--name-only", "-r", rev],
        text=True).splitlines()
    if "scripts/ovh_drive_cache_probe.py" in changed_paths:
        subprocess.run([PYTHON, str(SOURCE/"scripts/ovh_drive_cache_probe.py")], check=True, timeout=60)
        print(rev)
        return
    if "scripts/ovh_chat_activity_ui.py" in changed_paths and set(changed_paths)<={
            "scripts/ovh_chat_activity_ui.py","scripts/ovh_chat_preview_deploy.py",".github/workflows/ovh-chat-preview-deploy.yml"}:
        import sys
        sys.path.insert(0,str(SOURCE/"scripts"))
        from ovh_chat_activity_ui import deploy
        deploy(rev,SOURCE,PREVIEW,write_atomic,health,restart)
        return
    if {"training/forge-modeling/native_upload.js","training/forge-modeling/native_upload.py","training/forge-modeling/native_upload_qa.py","training/forge-modeling/native_detail_v1.py","training/forge-modeling/native_limb_v1.py","training/forge-modeling/native_animal_v1.py","training/forge-modeling/native_animal_edit_v1.py","training/forge-modeling/native_coat_v1.py","training/forge-modeling/native_landmarks_v1.py","training/forge-modeling/native_reference_v1.py"}.intersection(changed_paths) or "training/forge-modeling/native_character_v1.py" in changed_paths or "training/forge-modeling/native_model_library_v1.py" in changed_paths or "training/forge-modeling/native_guest_chat_v1.py" in changed_paths or "training/forge-modeling/native_vision_preflight.py" in changed_paths or "scripts/ovh_vision_runtime.py" in changed_paths or "training/forge-modeling/native_revision_v1.py" in changed_paths or "training/forge-modeling/native_authoring_v1.py" in changed_paths or "training/forge-modeling/native_authoring_job_v1.py" in changed_paths or "training/forge-modeling/swrlz_native_worker.py" in changed_paths or "training/forge-modeling/swrlz_native_job.py" in changed_paths or "training/forge-modeling/swrlz_native_geometry.py" in changed_paths or "training/forge-modeling/native_packet_ui_v1.js" in changed_paths or "training/forge-modeling/native_packet_ui_qa.py" in changed_paths or "training/forge-modeling/native_job_controls_v1.py" in changed_paths:
        deploy_native_worker(rev)
        return
    if "training/forge-modeling/swrlz_native_route.py" in changed_paths:
        deploy_native_route_correction(rev)
        return
    if "training/forge-modeling/swrlz_classifier_receipts.py" in changed_paths:
        deploy_classifier_evidence(rev)
        return
    if "training/forge-modeling/route_decision_receipts_v1.py" in changed_paths:
        deploy_route_receipts(rev)
        return
    if "scripts/ovh_native_route_inspect.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_native_route_inspect.py")],check=True,timeout=100)
        print(rev)
        return
    if any(p.startswith("hosting/slot-8445/") for p in changed_paths) and all(p.startswith("hosting/slot-8445/") or p in ("scripts/ovh_chat_preview_deploy.py",".github/workflows/ovh-chat-preview-deploy.yml") for p in changed_paths):
        subprocess.run(["/usr/bin/python3","-I","-c","import sys;sys.path.insert(0,"+repr(str(SOURCE/"scripts"))+");from ovh_static_hosting import publish;publish(8445,"+repr(rev)+")"],check=True,timeout=150)
        print("SWRLZ_DASHBOARD_ONLY_OK",flush=True)
        print(rev)
        return
    if "scripts/ovh_boot_metrics_admin.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/test_ovh_boot_metrics_admin.py")],check=True,timeout=20)
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_boot_metrics_admin.py"),"--check-live-sources"],check=True,timeout=25)
        import hashlib
        print("SWRLZ_BOOT_ADMIN_SHA256 "+hashlib.sha256((SOURCE/"scripts/ovh_boot_metrics_admin.py").read_bytes()).hexdigest(),flush=True)
        print("SWRLZ_BOOT_ADMIN_STAGED",flush=True)
        print(rev)
        return
    if "scripts/ovh_boot_metrics_inspect.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_boot_metrics_inspect.py")],check=True,timeout=120)
        print(rev)
        return
    if "scripts/ovh_vision_scheduler_deploy.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_vision_scheduler_deploy.py")],check=True,timeout=460)
        if any(p.startswith("hosting/slot-8445/") for p in changed_paths):
            subprocess.run(["/usr/bin/python3","-I","-c","import sys;sys.path.insert(0,"+repr(str(SOURCE/"scripts"))+");from ovh_static_hosting import publish;publish(8445,"+repr(rev)+")"],check=True,timeout=150)
            print("SWRLZ_SCHED_DASHBOARD_OK",flush=True)
        print(rev)
        return
    if "scripts/ovh_vision_warm_deploy.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_vision_warm_deploy.py")],check=True,timeout=460)
        print(rev)
        return
    if "scripts/ovh_vision_benchmark.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_vision_benchmark.py")],check=True,timeout=460)
        print(rev)
        return
    if "scripts/qa_vision_isolated.py" in changed_paths:
        subprocess.run(["/srv/swrlz/browser-venv/bin/python","-I",str(SOURCE/"scripts/qa_vision_isolated.py")],check=True,timeout=250)
        print(rev)
        return
    if set(changed_paths)&{"scripts/ovh_vision_connect.py","scripts/ovh_vision_runtime.py"}:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_vision_connect.py")],check=True,timeout=390)
        print(rev)
        return
    if "scripts/ovh_vision_stage.py" in changed_paths:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_vision_stage.py")],check=True,timeout=390)
        print(rev)
        return
    if set(changed_paths)&{"scripts/ovh_wheely_deploy.py","scripts/wheely.js","scripts/wheely.css","scripts/qa_wheely.py"}:
        subprocess.run([PYTHON,"-I",str(SOURCE/"scripts/ovh_wheely_deploy.py")],check=True,timeout=220)
        print(rev)
        return
    if ".deploy/account-storage/CONNECTED_TOOLS.json" in changed_paths:
        request = json.loads((SOURCE/".deploy/account-storage/CONNECTED_TOOLS.json").read_text())
        if request.get("mode") == "deploy-github-repo-panel":
            subprocess.run([PYTHON,"-I",str(SOURCE/"infra/account-storage/postgres/deploy_github_repo_panel.py")],check=True,timeout=240)
            print(rev)
            return
        if request.get("mode") == "inspect-github-repo-routing":
            subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/inspect_github_repo_routing.py")],check=True,timeout=45)
            print(rev)
            return
        if request.get("mode") == "activate-github-oauth-storage":
            if request.get("validated_ci_run") != 46305616226 or request.get("validated_stage_run") != 46305721088:
                raise RuntimeError("Unexpected GitHub OAuth activation request")
            subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/activate_github_oauth.py")],check=True,timeout=240)
            print(rev)
            return
        if request.get("mode") == "stage-github-oauth":
            subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/stage_github_oauth.py")],check=True,timeout=90)
            print(rev)
            return
        if request.get("mode") == "inspect-github-storage-callers":
            subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/inspect_github_storage_callers.py")],check=True,timeout=45)
            print(rev)
            return
        if request.get("mode") == "fix-account-notice-and-inspect-oauth":
            subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/fix_ovh_connected_tools_notice.py")],check=True,timeout=90)
            subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/inspect_github_oauth_contract.py")],check=True,timeout=45)
            print(rev)
            return
        if request.get("mode") != "inspect-connected-tools":
            raise RuntimeError("Unexpected connected-tools request")
        subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/inspect_ovh_connected_tools.py")],
                       check=True, timeout=150)
        print(rev)
        return
    if ".deploy/account-storage/CUTOVER.json" in changed_paths:
        request = json.loads((SOURCE/".deploy/account-storage/CUTOVER.json").read_text())
        if request.get("mode") != "activate-postgres-station" or request.get("validated_ci_run") != 46286697461:
            raise RuntimeError("Unexpected account cutover request")
        subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/cutover_ovh_station.py")],
                       check=True, timeout=240)
        print(rev)
        return
    if ".deploy/account-storage/STAGE.json" in changed_paths:
        request = json.loads((SOURCE/".deploy/account-storage/STAGE.json").read_text())
        if request.get("mode") != "stage-postgres-station":
            raise RuntimeError("Unexpected account staging request")
        subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/stage_ovh_station.py")],
                       check=True, timeout=240)
        print(rev)
        return
    if ".deploy/account-storage/FORGE.json" in changed_paths:
        request = json.loads((SOURCE/".deploy/account-storage/FORGE.json").read_text())
        if request.get("mode") == "stage-shared-account":
            name = "forge_account_stage.py"
        elif request.get("mode") == "activate-shared-account" and request.get("validated_stage_run") == 46574409196:
            name = "forge_account_activate.py"
        elif request.get("mode") == "activate-forge-projects" and request.get("validated_ci_run") == 46575939362:
            name = "forge_projects_activate.py"
        elif request.get("mode") == "activate-forge-agent" and request.get("validated_ci_run") == 46576616634:
            name = "forge_agent_activate.py"
        elif request.get("mode") == "stage-agent-grants-schema-v2":
            if request.get("validated_ci_run") != 46783423980:
                raise RuntimeError("Unreviewed grant schema request")
            name = "stage_agent_grants_schema.py"
        elif request.get("mode") == "stage-forge-connections-v2":
            if request.get("validated_source") != "112862df083d43786d98b1104623161393b8591b":
                raise RuntimeError("Unexpected staged candidate")
            name = "stage_connections_v2.py"
        elif request.get("mode") == "verify-engine-shared-account":
            subprocess.run(["/srv/swrlz/browser-venv/bin/python", "-I", str(SOURCE/"infra/account-storage/postgres/forge_engine_browser_qa.py")],
                           check=True, timeout=300)
            print(rev)
            return
        elif request.get("mode") == "verify-shared-account-live":
            subprocess.run([PYTHON, "-I", "-c", "import sys;sys.path.insert(0,"+repr(str(SOURCE/"infra/account-storage/postgres"))+");from forge_account_activate import verify;verify({})"],check=True,timeout=100)
            print("SWRLZ_FORGE_ACCOUNT_BACKEND_RECHECK_OK",flush=True)
            print(rev)
            return
        else:
            raise RuntimeError("Unexpected Forge account request")
        subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres"/name)],
                       check=True, timeout=240)
        print(rev)
        return
    if ".deploy/account-storage/SEMANTICS.json" in changed_paths:
        request = json.loads((SOURCE/".deploy/account-storage/SEMANTICS.json").read_text())
        if request.get("mode") != "read-only-account-semantics":
            raise RuntimeError("Unexpected account inspection request")
        subprocess.run([PYTHON, "-I", str(SOURCE/"infra/account-storage/postgres/inspect_account_semantics.py")],
                       check=True, timeout=45)
        print(rev)
        return
    memory=PREVIEW/"chatgpt_account_memory.py"
    ui=PREVIEW/"chat/§wyrlz/index.html"
    originals={p:p.read_bytes() for p in (TARGET,memory,ui)}
    # Shared model-production teaching applies to regular and embedded §C.
    import runpy
    model_production=runpy.run_path(str(SOURCE/"training/forge-modeling/model_production_v1.py"))
    updates={TARGET:model_production["patch_runtime_v2"](model_production["patch_runtime"](patch_v9(originals[TARGET].decode()))).encode(),
             memory:patch_memory(originals[memory].decode()).encode(),
             ui:model_production["patch_ui_v2"](patch_ui(originals[ui].decode())).encode()}
    for p,data in updates.items():
        if p.suffix==".py": ast.parse(data.decode())
    import sys
    helper_dir=SOURCE/"training/forge-modeling"
    sys.path.insert(0,str(helper_dir))
    import native_upload
    updates[ui]=native_upload.ui(updates[ui].decode(),helper_dir).encode()
    if b"200*1024*1024" not in updates[ui] or b"200 MiB" not in updates[ui]:
        raise RuntimeError("Native upload limit missing in candidate HTML")
    assert b"SC_SE_NATIVE_ACK_V2" in updates[TARGET] and b"SC_SE_NATIVE_ACK_V2" in updates[ui]
    print("SWRLZ_SC_SE_NATIVE_ACK_PATCH_OK",flush=True)  # Activity labels are revision-tolerant; acknowledgment remains required.
    changed=[]
    try:
        for p,data in updates.items():
            if data==originals[p]: continue
            backup=p.with_name(p.name+".ovh-"+rev[:12]+".bak")
            if not backup.exists():
                with backup.open("xb") as f: f.write(originals[p])
            write_atomic(p,data)
            changed.append(p)
        verify_local()
        subprocess.run([PYTHON, "-c", "from ovh_chat import app"], cwd=PREVIEW, check=True, timeout=45)
        restart()
        probe('code','Write a Python function double(x) that returns x multiplied by 2. Return only code.','code')
        probe('math','Hey §wyrlz, what is 2 + 2?','math')
        probe('native_model_ack','Create a native §E cube model. Give a one-sentence construction recipe only.',None,expect_native_ack=True)
        with urllib.request.urlopen("http://127.0.0.1:8766/chat/%C2%A7wyrlz/",timeout=15) as response:
            live=response.read()
        if b"200*1024*1024" not in live or b"200 MiB" not in live:
            raise RuntimeError("Native upload limit missing in served HTML")
        subprocess.run(["/srv/swrlz/browser-venv/bin/python",str(helper_dir/"native_upload_qa.py")],cwd=PREVIEW,check=True,timeout=85)
        print("SWRLZ_NATIVE_UPLOAD_LIVE_OK",flush=True)
        import http.cookiejar,uuid
        session=(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())), 'ovh-conversation-'+str(uuid.uuid4()))
        probe('social','Hello §wyrlz!','social',session)
        probe('followup','Doing fine I see your inference speed is pretty on point','conversation',session)
        probe('explain','What is RAM?','explain')
        # Use separate synthetic guest sessions, never real account history.
        chain=(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())), 'ovh-grounding-'+str(uuid.uuid4()))
        def employer(name):
            def check(answer):
                # Accept equivalent direct wording, not invented employment or location claims.
                clean=answer.strip().replace("**","").rstrip(".!").casefold()
                n=re.escape(name.casefold())
                return bool(re.fullmatch(r"(?:you (?:currently |now )?work (?:at|for) |you (?:said|mentioned)(?: that)? you (?:currently |now )?work (?:at|for) |your (?:current )?(?:workplace|employer) is )?"+n+r"(?: now| currently)?",clean))
            return check
        probe("grounding_statement","Doing great! Waiting for work at Northstar Lantern in about an hour",None,chain)
        probe("grounding_recall","Thank you can you tell me where I work at now",None,chain,employer("Northstar Lantern"),2)
        probe("grounding_correction","Actually I work at Copper Harbor now. My next shift begins tomorrow.",None,chain,min_history=4)
        probe("grounding_corrected","Where do I work now?",None,chain,employer("Copper Harbor"),2)
        probe("grounding_unknown","Where do I work? I haven't told you yet.",None,check=lambda a: bool(re.search(r"haven.t|not (?:told|shared|provided|know)|don.t know|unknown",a,re.I)) and not re.search(r"Northstar Lantern|Copper Harbor",a,re.I))
        other=(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())), 'ovh-grounding-'+str(uuid.uuid4()))
        probe("grounding_explicit_statement","I work at Silver Finch. My shift starts in two hours.",None,other)
        probe("grounding_explicit_recall","Where do I work?",None,other,employer("Silver Finch"),2)
        print("SWRLZ_CONVERSATION_GROUNDING_OK",file=__import__("sys").stderr,flush=True)
        cpu_receipt()
        subprocess.run([PYTHON,str(SOURCE/"scripts/ovh_extended_response_qa.py")],check=True,timeout=360)
    except Exception:
        for p in reversed(changed):
            write_atomic(p,originals[p])
        if changed:
            restart()
        raise
    subprocess.run(["/usr/bin/python3",str(SOURCE/"scripts/ovh_static_hosting.py")],check=True,timeout=180)
    print("SWRLZ_CHAT_PREVIEW_DEPLOY_OK")
    print(rev)

if __name__ == "__main__":
    main()

