"""SE568: additive delivery transform for bounded §C native geometry operations.

Do not rewrite the SHA-sealed source or create a second geometry document.
"""
from __future__ import annotations
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'runtime' / 'chat_geometry_tools_v11_568.js'


def section(source: str, label: str) -> str:
    a, b = f'/* SE568_{label}_START */', f'/* SE568_{label}_END */'
    if source.count(a) != 1 or source.count(b) != 1:
        raise ValueError('SE568 source section drift: ' + label)
    return source.split(a, 1)[1].split(b, 1)[0]


def once(source: str, original: str, replacement: str) -> str:
    if source.count(original) != 1:
        raise ValueError(f'SE568 native module anchor drift ({source.count(original)}): {original}')
    return source.replace(original, replacement, 1)


def apply(module: bytes) -> tuple[bytes, dict]:
    source = RUNTIME.read_text('utf8')
    shared, native, host = (section(source, part) for part in ('SHARED', 'ATELIER', 'HOST'))
    content = module.decode('utf8')
    # ModelAtelier owns the native geometry, guards, history and renderer.
    at = 'function seChatAtelierApply(op){'
    content = once(content, at,
                   shared + native + '\n' + at +
                   "if(se568GeometryOps.includes(op?.op))return se568NativeApply(op);")
    at = 'chatShapeEditable:se534ChatShapeEditable,chatAction:seChatAtelierApply,'
    content = once(content, at, at.replace('chatAction:',
                     'chatGeometryCapabilities:se568NativeCapability,chatAction:'))
    # The host validates both the exact approved context and every typed payload.
    at = 'function validateOperation(op,ctx){'
    declarations = ("const se568GeometrySchema='swrlz-native-geometry-v1';\n"
                    "const se568GeometryOps=Object.freeze(['mesh.inspect','mesh.audit','mesh.extract','mesh.compare','mesh.editVertices']);\n")
    context_wrapper = ("const se568PreviousContext=context;\n"
                       "context=function(...args){const value=se568PreviousContext.apply(this,args);"
                       "return se568AdvertiseGeometry(value);};\n")
    content = once(content, at, declarations + host + context_wrapper + at +
                   'if(se568GeometryOps.includes(op?.op))return se568ValidateGeometry(op,ctx);')
    at = 'for(const op of taken.operations)validateOperation(op,before);'
    content = once(content, at,
                   "if(taken.operations.length!==1&&taken.operations.some(op=>se568GeometryOps.includes(op?.op)))"
                   "throw Error('GEOMETRY_REQUIRES_SEPARATE_BATCH');" + at)
    result = content.encode('utf8')
    if len(result) >= 10_000_000:
        raise ValueError('SE568 delivery exceeds static module limit')
    return result, {'version': 'SE568', 'schema': 'swrlz-native-geometry-v1',
                    'sourceSha256': hashlib.sha256(source.encode('utf8')).hexdigest(),
                    'moduleSha256': hashlib.sha256(result).hexdigest(),
                    'operations': ['mesh.inspect', 'mesh.audit', 'mesh.extract', 'mesh.compare', 'mesh.editVertices'],
                    'nativeHistory': True, 'standaloneRender': False,
                    'chatPlannerCompatibility': 'separate-verification-required'}
