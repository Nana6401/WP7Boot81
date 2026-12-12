from pathlib import Path
import json,sys,hashlib,struct
root=Path.cwd();sys.path.insert(0,'work/analysis-deps');import pefile
p=json.loads((root/'outputs/bootloader/analysis/efi-kernel-debug-probe.json').read_text());event=p['kernel_debug_events'][0];k=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'))
export=next(e for e in k.DIRECTORY_ENTRY_EXPORT.symbols if e.name==b'KeBugCheckEx')
assert event['kind']=='KeBugCheckEx'
assert int(event['pc'],16)-int(p['kernel_entry']['image_base'],16)==export.address&~1
assert int(event['registers']['r0'],16)==0x5d
params=[int(event['registers'][name],16) for name in ['r1','r2','r3']]+[struct.unpack_from('<I',bytes.fromhex(event['memory']['sp']['hex']))[0]]
assert params==[2,0x1202000,0x11,0]
assert not p['faults']
report=dict(passed=True,original_kernel_called_KeBugCheckEx=True,bugcheck_code='0x5d',parameters=[hex(v) for v in params],scope='Cortex-A8 emulator, not measured Scorpion capabilities',kernel_entry_preserved=True)
(root/'outputs/driver-port/cpu-bugcheck-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
