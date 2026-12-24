"""Integrate asynchronous Lanternreach loading into the sealed engine candidate."""
def integrate_project_loading(source):
    replacements = [
        ('started=true;loadProject(structuredClone(wanted.data),{workspaceLocal:true});',
         'started=true;await efLanternreachOpenProject(structuredClone(wanted.data),{workspaceLocal:true});'),
        ('try{se175Restore(recovery,recoveryState)}catch{throw Error("PROJECT_CREATE_FAILED_RECOVERY_COPY_SAVED")}',
         'try{await se175Restore(recovery,recoveryState)}catch{throw Error("PROJECT_CREATE_FAILED_RECOVERY_COPY_SAVED")}'),
        ('if(started&&recovery)try{se175Restore(recovery,recoveryState)}catch',
         'if(started&&recovery)try{await se175Restore(recovery,recoveryState)}catch'),
        ('function se175Restore(recovery,state){loadProject(structuredClone(recovery.data),{workspaceLocal:true});',
         'async function se175Restore(recovery,state){await efLanternreachOpenProject(structuredClone(recovery.data),{workspaceLocal:true});'),
        ('try{window.SWYRL_ENGINE_AGENT.loadScene(native);ModelAtelier.syncProject();',
         'try{await efLanternreachOpenProject(native);ModelAtelier.syncProject();'),
        ('try{window.SWYRL_ENGINE_AGENT.loadScene(recovery);ModelAtelier.syncProject()}catch{}throw error',
         'try{await efLanternreachOpenProject(recovery);ModelAtelier.syncProject()}catch{}throw error'),
        ('return true;opened=true}catch(error){if(started&&recovery)',
         'opened=true;return true}catch(error){if(started&&recovery)'),
    ]
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError("Lanternreach integration anchor missing or ambiguous: " + old)
        source = source.replace(old, new, 1)
    return source
