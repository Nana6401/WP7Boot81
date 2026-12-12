from pathlib import Path
import sys, ctypes, json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'work/extract-wince-rom'))
import winmob_extract.compress as comp
from winmob_extract.imgfs import extract_imgfs

native = ctypes.WinDLL('ntdll')
ulong = ctypes.c_ulong
ws, frag = ulong(), ulong()
status = native.RtlGetCompressionWorkSpaceSize(4, ctypes.byref(ws), ctypes.byref(frag))
if status != 0:
    raise RuntimeError(f'Workspace status {status}')
workspace = ctypes.create_string_buffer(max(ws.value, frag.value))
reference = comp.xpress_huffman_decompress
counts = dict(compared=0, native=0, fallback=0, mismatches=0)

def decompress(src, out_size):
    source = ctypes.create_string_buffer(src)
    target = ctypes.create_string_buffer(out_size)
    written = ulong()
    status = native.RtlDecompressBufferEx(4, target, out_size, source, len(src), ctypes.byref(written), workspace)
    result = target.raw[:written.value] if status == 0 and written.value == out_size else None
    if result is None:
        counts['fallback'] += 1
        return reference(src, out_size)
    if counts['compared'] < 32:
        expected = reference(src, out_size)
        counts['compared'] += 1
        if result != expected:
            counts['mismatches'] += 1
            raise RuntimeError('Native/reference decompression mismatch')
    counts['native'] += 1
    return result

comp.xpress_huffman_decompress = decompress
data = (root / 'outputs/firmware-backups/os-new.nb').read_bytes()
base = 0x1697400
print(f'Carved IMGFS at {base:#x}', flush=True)
extract_imgfs(data[base:], str(root / 'outputs/extracted/lumia800-imgfs-native'), 0x1c2)
(root / 'outputs/extracted/lumia800-decompression-validation.json').write_text(json.dumps(counts, indent=2))
print(counts, flush=True)
