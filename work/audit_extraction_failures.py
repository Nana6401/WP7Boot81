from pathlib import Path
import sys,inspect,ast,json,ctypes
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/extract-wince-rom'))
import winmob_extract.imgfs as imgfs
import winmob_extract.compress as comp
native=ctypes.WinDLL('ntdll');U=ctypes.c_ulong
ws,fragment=U(),U()
assert native.RtlGetCompressionWorkSpaceSize(4,ctypes.byref(ws),ctypes.byref(fragment))==0
workspace=ctypes.create_string_buffer(max(ws.value,fragment.value))
def decompress(data,n):
    source=ctypes.create_string_buffer(data);target=ctypes.create_string_buffer(n);written=U()
    status=native.RtlDecompressBufferEx(4,target,n,source,len(data),ctypes.byref(written),workspace)
    if status or written.value!=n:raise RuntimeError('Native decompression failed in extraction audit')
    return target.raw[:n]
comp.xpress_huffman_decompress=decompress
failures=[]
def record(kind,state):
    item=dict(kind=kind,name=state.get('name'),declared_bytes=state.get('file_size'),
              index_pointer=hex(state.get('indexptr',0)),index_bytes=state.get('indexsize'))
    if kind=='file':item['decoded_bytes']=len(state.get('fdata') or b'')
    else:
        item['header_bytes']=len(state.get('header') or b'')
        item['raw_record_hex']=(state.get('header') or b'').hex()
        item['section_names']=list(state.get('sec_data',{}))
    failures.append(item)
class Instrument(ast.NodeTransformer):
    def visit_AugAssign(self,node):
        if isinstance(node.target,ast.Name) and node.target.id in ('files_fail','mods_fail'):
            kind='file' if node.target.id=='files_fail' else 'module'
            call=ast.Expr(value=ast.Call(func=ast.Name(id='_audit_record',ctx=ast.Load()),
                args=[ast.Constant(value=kind),ast.Call(func=ast.Name(id='locals',ctx=ast.Load()),args=[],keywords=[])],keywords=[]))
            return [node,ast.copy_location(call,node)]
        return node
tree=Instrument().visit(ast.parse(inspect.getsource(imgfs.extract_imgfs)))
ast.fix_missing_locations(tree)
namespace=dict(imgfs.__dict__);namespace['_audit_record']=record
exec(compile(tree,'<audited-original-imgfs-parser>','exec'),namespace)
data=(root/'outputs/firmware-backups/os-new.nb').read_bytes()[0x1697400:]
namespace['extract_imgfs'](data,str(root/'work/extraction-audit'),0x1c2,fs_mode='no')
report=dict(parser_replayed_without_file_emission=True,failures=failures,
            zero_size_file_failures=sum(f['kind']=='file' and f['declared_bytes']==0 for f in failures),
            limitation='Uses the existing best-effort IMGFS parser and validated native decompressor; not an independent complete ROM-format validation.')
(root/'outputs/verification/extraction-failures.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
