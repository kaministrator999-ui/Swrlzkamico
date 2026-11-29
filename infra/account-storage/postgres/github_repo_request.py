"""Explicit per-message repository reads. Never changes the account default."""
import re
from fastapi import HTTPException

NAME=r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}"
PATTERNS=(
    re.compile(r"(?i)https://github\.com/("+NAME+r")(?=$|[\s,;!?)]|\.(?:\s|$))"),
    re.compile(r"(?i)\b(?:repo(?:sitory)?|in|from|on)\s+[\"'\x60]?("+NAME+r")(?=$|[\s,;!?)\"'\x60])"),
    re.compile(r"(?i)^\s*@GitHub\s+("+NAME+r")(?=$|\s)"),
)
WRITE=re.compile(r"(?i)\b(?:write|create|edit|modify|delete|rename|commit|push|merge|deploy|dispatch|approve|confirm|update|fix|implement|remove|add|patch|change|replace)\b")
READ=re.compile(r"(?i)\b(?:read|inspect|review|analy[sz]e|list|show|check|find|search|browse|summari[sz]e|explain|compare|status|inventory|files|structure|contents|look|open)\b")

def targets(prompt):
    s=str(prompt or "")
    if len(s)>4000:return []
    found=[]
    for pattern in PATTERNS:
        for m in pattern.finditer(s):
            name=m.group(1).rstrip(".")
            if any(part in (".","..","") for part in name.split("/")):continue
            if name.casefold() not in {n.casefold() for n in found}:found.append(name)
    return found

def explicit(prompt):
    return bool(targets(prompt) and (READ.search(str(prompt)) or WRITE.search(str(prompt)) or re.search(r"(?i)@github|\brepo(?:sitory)?\b",str(prompt))))

def clean_prompt(prompt):
    s=str(prompt)
    for pattern in PATTERNS:
        s=pattern.sub(" ",s)
    return re.sub(r"\s+"," ",s).strip()

def file_hint(prompt):
    s=clean_prompt(prompt)
    # Only a concrete filename/path, not prose or a model-chosen target.
    match=re.search(r"(?i)\b(?:read|show|open|inspect|explain|review)\s+(?:the\s+)?(?:file\s+)?[\x60\"']?([A-Za-z0-9_./-]+\.(?:md|txt|py|js|jsx|ts|tsx|json|yaml|yml|html|css|sql|rs|go|java|kt|sh|toml|ini|xml))\b",s)
    return match.group(1) if match else None

def answer(g,user,prompt):
    names=targets(prompt)
    if not names:
        return "Name the repository as owner/repository.",None
    if WRITE.search(clean_prompt(prompt)):
        return "Explicit-repository writes are not enabled in this migration yet. No repository was modified. Existing approval and write restrictions remain in force.",None
    if not READ.search(str(prompt)):
        return "Specify what to read or inspect in the named repository. No repository was modified.",None
    if len(names)>4:
        return "Please name at most four repositories for one inspection.",None
    if not str(user or "").startswith("google:"):
        return "Sign in with Google and connect GitHub before inspecting repositories.",None
    try:
        rec=g._load(g._config(),user)
        if not rec:
            return "Connect GitHub first.",None
    except HTTPException:
        return "GitHub connection could not be verified.",None
    reports=[]
    context=None
    for name in names:
        try:
            repo=g._repo_name(name)
            check=g._effective_access(rec,repo,"read")
            if not check.get("allowed"):
                reports.append("Access unavailable for "+repo+".");continue
            repo=check["repository"]
            branch=check["defaultBranch"]
            hint=file_hint(prompt)
            if hint:
                result=g._read_repository_by_name(rec,repo,branch,hint)
            else:
                result=g._github_repo_stats(rec,repo,branch,"")
            reports.append(str(result))
        except HTTPException:
            reports.append("GitHub could not verify read access to "+name+". No fallback repository was used.")
        except Exception:
            reports.append("Repository inspection could not be completed for "+name+". No fallback repository was used.")
    return "\n\n".join(reports),context
