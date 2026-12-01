#!/usr/bin/env python3
"""Report only redacted AST of the inspected account implementation; no runtime imports."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path("/srv/swrlz/staging/chat-ovh-preview")
FILES = {
    "account_chat_store.py": (
        "ca6330361ce4c2d1178e9bf6275795c002a56b1f23bac00efb10fdad695ccb0c",
        {"load_login", "revoke_login", "configured"},
    ),
    "station.py": (
        "807d564471303f547756f4abeae2325e99b2dc5eb40f32f5658849793a10e357",
        {"_session", "_refresh_account_chat", "_account_session", "account_status",
         "account_me", "account_google", "account_logout"},
    ),
}
# Only known non-secret literals. Every other string/bytes literal is replaced,
# including docstrings, URLs, tokens, embedded data and default secret values.
SAFE = set("""ok code user owner sub subject email email_verified emailVerified name picture
iss aud exp iat provider google authenticated durable authority sid session state revision
expected_revision updated_at updatedAt created_at createdAt version threads messages activeThreadId
threadId currentThreadId thread_id id title role text content data value nonce index count chunks
chunk_count chunkCount sha256 checksum payload format encoding ciphertext cipher expires expires_at
ttl login chat account profile history result error status credential cookie secure httponly samesite
lax strict none GET POST SET DEL EXISTS EX PX NX XX EVAL GETDEL application/json
/api/account/status /api/account/me /api/account/google /api/account/logout
swrlz_hf_account swrlz_hf_session accounts.google.com https://accounts.google.com
SWRLZ_GOOGLE_CLIENT_ID ACCOUNT_SESSION_INVALID GOOGLE_AUTH_UNAVAILABLE GOOGLE_CREDENTIAL_INVALID
GOOGLE_CREDENTIAL_REQUIRED encrypted-upstash-google-account-chat utf-8 ascii
""".split())
SAFE.update(["", "/", ":", "-", "_", ".", ",", "=", " ", "utf8"])
# Account state keys and identifiers, not credential values.
SAFE.update("""schema google: google_ google- google/ guest anonymous anon accountOwner account_owner ownerId owner_id ownerKey owner_key accountId account_id activeRequest active_request activeGeneration active_generation generation active activeThread active_thread selectedThreadId selected_thread_id activeThreadId active_thread_id current_thread current_thread_id displayName display_name name googleClientId accountSession account_session sid swrlz_hf_sid swrlz_hf_chat swrlz_hf_chat_session swrlz_hf_session swrlz_session chat_session accountKey account_key""".split())


class Redact(ast.NodeTransformer):
    def visit_Constant(self, node):
        if isinstance(node.value, bytes) or (isinstance(node.value, str) and node.value not in SAFE):
            return ast.copy_location(ast.Constant("<redacted>"), node)
        return node
    def visit_JoinedStr(self, node):
        # Preserve structure while masking literal segments.
        return self.generic_visit(node)

def main():
    for name, (digest, selected) in FILES.items():
        path = ROOT / name
        if not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise RuntimeError("Expected source not present: " + name)
        data = path.read_bytes()
        if len(data) > 2 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError("Source drift; refresh read-only inventory before inspecting " + name)
        tree = ast.parse(data)
        # The dictionary keys of the reviewed load_chat return are interface
        # names only (not values). Expose exactly those five keys.
        if name == "account_chat_store.py" and selected is None:
            fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "load_chat")
            returns = [n.value for n in ast.walk(fn) if isinstance(n, ast.Return) and isinstance(n.value, ast.Dict)]
            assert len(returns) == 1 and len(returns[0].keys) == 5
            keys = [k.value for k in returns[0].keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            assert len(keys) == 5 and all(k.isascii() and k.replace("_", "").isalnum() and len(k) <= 32 for k in keys)
            print("STATION_CHAT_STATE_KEYS", ",".join(keys))
            SAFE.update(keys)
        print("=== REDACTED ACCOUNT SEMANTICS", name, "===")
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                print(ast.unparse(node))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if selected is None or node.name in selected:
                    print(ast.unparse(Redact().visit(node)))
            elif selected is None and isinstance(node, (ast.Assign, ast.AnnAssign, ast.ClassDef)):
                print(ast.unparse(Redact().visit(node)))
    # Bounded static interface inventory; no runtime account values.
    ui = ROOT / "chat/§wyrlz/index.html"
    raw = ui.read_bytes()
    assert len(raw) < 5_000_000
    source = raw.decode("utf-8")
    print("FORGE_UI_SHA256", hashlib.sha256(raw).hexdigest())
    for term in ("SwrlzForgeEmbedV1", "swrlz-forge-account-changed", "forge-embed-v1.js", "/api/account/me", "/api/account/google", "/api/account/logout", "DOMContentLoaded", "frame-ancestors", "forgeEmbed"):
        print("FORGE_UI_ANCHOR", term, source.count(term))
    # Only names and line locations, not raw HTML or JS constants.
    import re
    for match in re.finditer(r"\b(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", source):
        name = match.group(1)
        if re.search(r"account|google|sign.?in|logout|sync|boot|init", name, re.I):
            print("FORGE_UI_FUNCTION", name, source.count("\n", 0, match.start())+1)
    # Bounded source-only slices of the known account call sites. Mask long
    # opaque strings and credential-shaped constants; no live requests.
    for term in ("/api/account/me", "/api/account/google", "/api/account/logout"):
        for match in re.finditer(re.escape(term), source):
            piece = source[max(0,match.start()-550):match.end()+800]
            piece = re.sub(r"[A-Za-z0-9_+/=-]{64,}", "<opaque>", piece)
            print("FORGE_UI_CALLSITE", term, json.dumps(piece, ensure_ascii=True))
    print("SWRLZ_ACCOUNT_SEMANTICS_OK")

if __name__ == "__main__":
    main()
