import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from delivery_chat_geometry_v11_568 import apply
source=('function seChatAtelierApply(op){' +
        'chatShapeEditable:se534ChatShapeEditable,chatAction:seChatAtelierApply,' +
        'function validateOperation(op,ctx){' +
        'for(const op of taken.operations)validateOperation(op,before);').encode('utf8')
output,receipt=apply(source)
assert output.count(b'se568NativeApply(op)')==2
assert b'chatGeometryCapabilities:se568NativeCapability' in output
assert b'GEOMETRY_REQUIRES_SEPARATE_BATCH' in output
assert receipt['nativeHistory'] and not receipt['standaloneRender']
try:apply(source.replace(b'function validateOperation(op,ctx){',b''))
except ValueError as exc:assert 'anchor drift' in str(exc)
else:raise AssertionError('missing host anchor should fail closed')
print('SE568_NATIVE_DELIVERY_ANCHOR_PASS')
