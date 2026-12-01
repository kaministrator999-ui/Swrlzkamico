"""Hash-bound integration of the live Chat account UI with the restored broker."""
import hashlib

EXPECTED="12f0c264f10451075d42da32dba53fcd5bd6b6176b2f0affc76226852b7bea6a"
MARKER="OVH_FORGE_SHARED_ACCOUNT_V1"

def once(source, before, after):
    if source.count(before)!=1:
        raise ValueError("Chat UI anchor drift: "+before[:80])
    return source.replace(before,after,1)

def patch_ui(source, *, verify_hash=True):
    if verify_hash and hashlib.sha256(source.encode()).hexdigest()!=EXPECTED:
        raise ValueError("Chat UI source drift")
    if MARKER in source:
        raise ValueError("Chat UI already patched")
    source=once(source, "</head>", '<script src="/forge/embed-client.js"></script>\n</head>')
    source=once(source, "const url = LEGACY_ACCOUNT_ORIGIN + path;",
        "const url = (window.SwrlzForgeEmbedV1?.embedded ? location.origin : LEGACY_ACCOUNT_ORIGIN) + path;")
    source=once(source, "const renderGoogle = async () => {", """const renderGoogle = async () => {
        // OVH_FORGE_SHARED_ACCOUNT_V1: embedded login belongs to the parent popup.
        if(window.SwrlzForgeEmbedV1?.embedded){
          googleSlot.replaceChildren();
          const connect=document.createElement("button");
          connect.type="button";connect.textContent="Sign in with Google";
          connect.addEventListener("click",()=>window.SwrlzForgeEmbedV1.requestSignIn());
          googleSlot.append(connect);
          return;
        }""")
    source=once(source, "      refreshAccount();\n      const setMenu = (open) => {", """      window.addEventListener("swrlz-forge-account-changed",()=>void refreshAccount());
      refreshAccount();
      const setMenu = (open) => {""")
    return source
