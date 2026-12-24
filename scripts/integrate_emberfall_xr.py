"""Keep native XR tracking while isolating Emberfall gameplay locomotion."""
def integrate_emberfall_xr(source):
    replacements = [
        ('function se192MoveFrame(dt){', 'function se192MoveFrame(dt){if(typeof ef194!=="undefined"&&ef194.session)return;'),
        ('function se191XRInstallLanding(){', 'function se191XRInstallLanding(){if(typeof ef194!=="undefined"&&ef194.session){se191XR.reason="Emberfall third-person tracking";return true}'),
        ('function se193XRCameraFrame(dt){', 'function se193XRCameraFrame(dt){if(typeof ef194!=="undefined"&&ef194.session)return;'),
        ('se191XRInstallLanding();se181XR.controllers=', 'se191XRInstallLanding();if(typeof ef194!=="undefined"&&ef194.session)ef194MoveCamera(true);se181XR.controllers='),
        ('function se181XRRelease(){', 'function se181XRRelease(){if(typeof ef194!=="undefined"&&ef194.session)ef194ReleaseCameraRig(ef194.session);'),
    ]
    for old,new in replacements:
        if source.count(old)!=1:
            raise ValueError("XR integration anchor missing or ambiguous: "+old)
        source=source.replace(old,new,1)
    return source
