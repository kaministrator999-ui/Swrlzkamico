"""Simplify the connected-tools panel without removing existing handler nodes."""
import re
def patch_ui(s):
    def one(old,new):
        nonlocal s
        assert s.count(old)==1, "Panel anchor drift: "+old[:80]
        s=s.replace(old,new,1)
    one('<label for="githubRepoSelect">Repository</label>','<label for="githubRepoSelect">Default repository (optional)</label>')
    one('<option value="">Choose a repository…</option>','<option value="">No default repository</option>')
    one('new Option("Choose a repository…","")','new Option("No default repository","")')
    one('<input id="githubRepoManual"', '<p class="github-connect-status" style="margin:8px 0">Name a repository in chat to inspect it, for example owner/repository. Access and write approvals remain server-controlled.</p>\n          <div hidden style="display:none" aria-hidden="true">\n          <input id="githubRepoManual"')
    one('<button id="githubAuthorizeAccess" type="button" hidden>Authorize required access</button>','</div>\n          <button id="githubAuthorizeAccess" type="button" hidden>Authorize required access</button>')
    one('githubRepoSelect.addEventListener("change",()=>{if(githubRepoSelect.value)githubRepoManual.value=githubRepoSelect.value;});','githubRepoSelect.addEventListener("change",()=>{githubRepoManual.value=githubRepoSelect.value;githubRepoSave.click();});')
    one('githubRepoSave.disabled=true;', 'githubRepoSave.disabled=true;githubRepoSelect.disabled=true;')
    one('finally{githubRepoSave.disabled=false;}', 'finally{githubRepoSave.disabled=false;githubRepoSelect.disabled=false;}')
    one('githubConnectStatus.textContent="Selected "+data.repo+" for read-only §tart.";githubRepoSelect.value=data.repo;', 'githubConnectStatus.textContent=data.repo?"Default repository: "+data.repo+".":"No default repository selected.";githubRepoSelect.value=data.repo||"";')
    one('Invalid Space setting: ', 'Invalid OVH server configuration: ')
    one('Replace that value privately in Hugging Face and refresh.', 'Ask the server administrator to correct it privately.')
    return s

def patch_default(s):
    old="    name = _repo_name(payload.get("
    # AST-based insertion, preserving all existing auth and origin guards.
    import ast
    t=ast.parse(s)
    n=next(x for x in t.body if isinstance(x,ast.AsyncFunctionDef) and x.name=="choose_repository")
    target=next(x for x in n.body if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="name" for y in x.targets))
    assert isinstance(target.value,ast.Call) and isinstance(target.value.func,ast.Name) and target.value.func.id=="_repo_name"
    lines=s.splitlines(keepends=True)
    lines[target.lineno-1:target.lineno-1]=['    if isinstance(payload, dict) and payload.get("repository") == "":\n','        record["repo"] = ""\n','        _save(c, user_id, record)\n','        return {"ok": True, "repo": ""}\n']
    out="".join(lines);ast.parse(out);return out
